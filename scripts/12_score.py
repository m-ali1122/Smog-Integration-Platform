#!/usr/bin/env python
"""Score candidates per corpus/scoring/RUBRIC.md (decision 0001). Stage A relevance only (x2 until stage B exists)."""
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
import corpuslib as cl  # noqa: E402

COLS = ["openalex_id", "doi", "title", "year", "venue_name", "publisher", "phase", "primary_bucket", "s_venue",
        "s_impact", "s_relevance", "s_region", "s_method", "s_recency", "total", "rank_overall", "rank_in_bucket",
        "selected", "reason", "s_relevance_stage_a", "buckets", "excluded", "tier"]  # last 4 = documented extras


def pct_rank(s: pd.Series) -> pd.Series:
    return s.rank(pct=True, method="average")


def exclusion(r) -> str | None:
    if r["is_retracted"]:
        return "retracted"
    if r["type"] not in ("article", "review"):
        return f"type={r['type']}"
    if r["language"] not in (None, "en") and not pd.isna(r["language"]):
        return f"non-English ({r['language']})"
    return None


def score_df(cand: pd.DataFrame, venues: pd.DataFrame | None) -> pd.DataFrame:
    df = cand.copy()
    # relevance (stage A x2) -- recomputed from title+abstract so scoring is deterministic from the table
    a = df.apply(lambda r: cl.relevance_stage_a(r["title"], r["abstract"] if pd.notna(r["abstract"]) else None), axis=1)
    df["s_relevance_stage_a"] = [x[0] for x in a]
    df["s_relevance"] = (df["s_relevance_stage_a"] * 2).round(2)
    df["primary_bucket"] = [x[1] for x in a]
    df["buckets"] = [json.dumps(sorted(x[2])) for x in a]
    # venue
    vq: dict[str, str] = {}
    vp: dict[str, float] = {}
    if venues is not None and len(venues):
        for _, v in venues.iterrows():
            if pd.notna(v.get("sjr_best_quartile")) and v.get("sjr_best_quartile"):
                vq[v["venue_id"]] = v["sjr_best_quartile"]
            if pd.notna(v.get("citedness_pct")):
                vp[v["venue_id"]] = float(v["citedness_pct"])
    def s_venue(r) -> float:
        if r["venue_id"] in vq:
            return cl.s_venue_from_quartile(vq[r["venue_id"]])
        if r["venue_id"] in vp:
            return round(vp[r["venue_id"]] * 25, 2)
        return 3.0
    df["s_venue"] = df.apply(s_venue, axis=1)
    # impact
    fw = pct_rank(df["fwci"].astype(float))
    cp = df["citation_pct"].astype(float)
    df["s_impact"] = (cp.fillna(fw).fillna(0) * 20).round(2)
    # region / method / recency
    df["s_region"] = df.apply(lambda r: cl.s_region(json.loads(r["region_tags"]) if isinstance(r["region_tags"], str) else cl.region_tags(r["title"], r["abstract"])), axis=1)
    df["s_method"] = df.apply(lambda r: cl.s_method(r["abstract"] if pd.notna(r["abstract"]) else None, r["title"]), axis=1)
    df["s_recency"] = df["year"].apply(lambda y: cl.s_recency(None if pd.isna(y) else int(y)))
    df["total"] = (df[["s_venue", "s_impact", "s_relevance", "s_region", "s_method", "s_recency"]].sum(axis=1)).round(2)
    df["excluded"] = df.apply(exclusion, axis=1)
    elig = df["excluded"].isna()
    df["rank_overall"] = df["total"].where(elig).rank(ascending=False, method="first")
    df["rank_in_bucket"] = df["total"].where(elig).groupby(df["primary_bucket"]).rank(ascending=False, method="first")
    df["selected"] = False
    df["reason"] = ""
    df["tier"] = ""
    return df.sort_values(["total", "openalex_id"], ascending=[False, True]).reset_index(drop=True)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.parse_args()
    cand = pd.read_parquet(CORPUS / "candidates.parquet")
    vpath = CORPUS / "venues.parquet"
    venues = pd.read_parquet(vpath) if vpath.exists() else None
    df = score_df(cand, venues)
    SCORING.mkdir(parents=True, exist_ok=True)
    df[COLS].to_csv(SCORING / "scored.csv", index=False)
    print(f"scored {len(df)} rows; excluded={df.excluded.notna().sum()}; venues table={'yes' if venues is not None else 'NO (venue score = 3)'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
