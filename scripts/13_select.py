#!/usr/bin/env python
"""Preliminary selection per RUBRIC: per-bucket quotas, relevance floor s_relevance >= 12, fill by overall rank."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "corpus"))
from lib.paths import CORPUS, SCORING  # noqa: E402

FLOOR = 12.0
VENUE_FLOOR = 8.0  # Q3 or better (or OpenAlex-citedness fallback >= 8)
QUOTA = {"1a": 25, "1b": 12}      # per bucket
TARGET = {"1a": 350, "1b": 200}   # total fill target per phase (RUBRIC: 300-400 / 150-250)


def select(df: pd.DataFrame, floor: float = FLOOR, quota: dict | None = None, target: dict | None = None,
           venue_floor: float = VENUE_FLOOR) -> pd.DataFrame:
    """selected = every paper passing all floors; tier=core for the per-bucket-quota/fill set, else extended."""
    quota, target = quota or QUOTA, target or TARGET
    df = df.copy()
    df["buckets_l"] = df["buckets"].apply(lambda s: json.loads(s) if isinstance(s, str) else [])
    df["selected"] = False
    df["reason"] = ""
    ok = df["excluded"].isna() & (df["s_relevance"] >= floor) & (df["s_venue"] >= venue_floor)
    df["tier"] = ""
    df.loc[df["excluded"].notna(), "reason"] = "excluded: " + df["excluded"].fillna("")
    low = df["excluded"].isna() & (df["s_relevance"] < floor)
    df.loc[low, "reason"] = df.loc[low, "s_relevance"].apply(lambda v: f"below relevance floor (s_relevance={v}<{floor})")
    lowv = df["excluded"].isna() & ~low & (df["s_venue"] < venue_floor)
    df.loc[lowv, "reason"] = df.loc[lowv, "s_venue"].apply(lambda v: f"below venue floor (s_venue={v}<{venue_floor}, worse than Q3)")
    df = df.sort_values(["total", "openalex_id"], ascending=[False, True])
    buckets = sorted({b for l in df["buckets_l"] for b in l})
    for ph in ("1a", "1b"):
        pool = df["phase"].eq(ph) & ok
        # scarcest bucket first so small buckets are not starved by the large ones
        sizes = {b: int((pool & df["buckets_l"].apply(lambda l, b=b: b in l)).sum()) for b in buckets}
        for b in sorted(buckets, key=lambda b: (sizes[b], b)):
            m = pool & ~df["selected"] & df["buckets_l"].apply(lambda l, b=b: b in l)
            take = df[m].head(quota[ph]).index
            for n, i in enumerate(take, 1):
                df.loc[i, ["selected", "tier", "reason"]] = [True, "core", f"selected (core): bucket quota {b} (#{n} by total among eligible {ph}; pool {sizes[b]})"]
        need = target[ph] - int((df["selected"] & df["phase"].eq(ph)).sum())
        if need > 0:
            take = df[pool & ~df["selected"]].head(need).index
            for i in take:
                df.loc[i, ["selected", "tier", "reason"]] = [True, "core", f"selected (core): overall-rank fill to {ph} target {target[ph]}"]
    ext = ok & ~df["selected"]
    df.loc[ext, ["selected", "tier"]] = [True, "extended"]
    df.loc[ext, "reason"] = "selected (extended): passes all floors, outside core quota set"
    return df.drop(columns=["buckets_l"])


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.parse_args()
    sc = pd.read_csv(SCORING / "scored.csv")
    cand = pd.read_parquet(CORPUS / "candidates.parquet")[["openalex_id", "is_review", "oa_status", "best_oa_pdf_url", "oa_urls"]]
    df = select(sc)
    df[["openalex_id", "doi", "title", "year", "venue_name", "publisher", "phase", "primary_bucket", "s_venue", "s_impact", "s_relevance", "s_region", "s_method", "s_recency", "total", "rank_overall", "rank_in_bucket", "selected", "reason", "s_relevance_stage_a", "buckets", "excluded", "tier"]].to_csv(SCORING / "scored.csv", index=False)
    out = df[df["selected"]].merge(cand, on="openalex_id", how="left").sort_values(["total", "openalex_id"], ascending=[False, True])
    out.to_csv(CORPUS / "selected.csv", index=False)
    print(f"selected {len(out)}: " + str(out.groupby(["phase", "tier"]).size().to_dict()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
