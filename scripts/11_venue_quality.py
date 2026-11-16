#!/usr/bin/env python
"""Venue quality -> corpus/venues.parquet.

Preferred: SCImago Journal Rank CSV (raw/scimago/scimagojr_<year>.csv), joined by ISSN, best quartile.
scimagojr.com sits behind a Cloudflare challenge for scripts (HTTP 403 'Just a moment'); we do NOT try to bypass it.
If the user drops a manually downloaded CSV at corpus/raw/scimago/scimagojr_<year>.csv it is used automatically.
Fallback (logged in ISSUES): OpenAlex source summary_stats (2yr_mean_citedness, h_index) -> citedness percentile
among candidate venues (RUBRIC s_venue fallback).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from lib.paths import CORPUS, CORPUS_RAW, USER_AGENT  # noqa: E402

SCI = CORPUS_RAW / "scimago"
SRC_CACHE = CORPUS_RAW / "openalex_sources"


def try_download_scimago(year: int) -> Path | None:
    dest = SCI / f"scimagojr_{year}.csv"
    if dest.exists():
        return dest
    url = f"https://www.scimagojr.com/journalrank.php?out=xls&year={year}"
    try:
        r = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=60)
    except requests.RequestException as e:
        print("SCImago download error:", e)
        return None
    if r.status_code == 200 and r.content[:200].count(b";") > 3 and b"<html" not in r.content[:300].lower():
        SCI.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(r.content)
        (SCI / f"scimagojr_{year}.download.json").write_text(json.dumps({"url": url, "date": datetime.now(timezone.utc).isoformat()}))
        return dest
    print(f"SCImago {year}: HTTP {r.status_code}, not a CSV (Cloudflare challenge?) -> fallback")
    return None


def issn_set(x) -> set[str]:
    return {re.sub(r"[^0-9Xx]", "", s).upper() for s in re.split(r"[,; ]+", str(x or "")) if len(re.sub(r"[^0-9Xx]", "", s)) == 8}


def fetch_sources(ids: list[str]) -> list[dict]:
    """OpenAlex /sources by id (cached). 100 ids per request."""
    SRC_CACHE.mkdir(parents=True, exist_ok=True)
    out = []
    key_env = os.environ.get("OPENALEX_API_KEY")
    for i in range(0, len(ids), 100):
        chunk = ids[i:i + 100]
        p = SRC_CACHE / (hashlib.sha1("|".join(chunk).encode()).hexdigest() + ".json")
        if p.exists():
            out.extend(json.loads(p.read_text()))
            continue
        params = {"filter": "openalex:" + "|".join(chunk), "per-page": 100,
                  "select": "id,display_name,issn_l,issn,summary_stats,host_organization_name"}
        if key_env:
            params["api_key"] = key_env
        time.sleep(1.1)
        r = requests.get("https://api.openalex.org/sources", params=params, headers={"User-Agent": USER_AGENT}, timeout=60)
        r.raise_for_status()
        res = r.json()["results"]
        p.write_text(json.dumps(res))
        out.extend(res)
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--year", type=int, default=None, help="SCImago year to try (default: newest available 2024..2022)")
    a = ap.parse_args()
    cand = pd.read_parquet(CORPUS / "candidates.parquet")
    vids = sorted(cand["venue_id"].dropna().unique())
    sci_path, sci_year = None, None
    for y in ([a.year] if a.year else [2024, 2023, 2022]):
        existing = SCI / f"scimagojr_{y}.csv"
        sci_path = existing if existing.exists() else try_download_scimago(y)
        if sci_path:
            sci_year = y
            break
    srcs = fetch_sources(vids)
    rows = []
    for s in srcs:
        st = s.get("summary_stats") or {}
        rows.append({"venue_id": s["id"].rsplit("/", 1)[-1], "venue_name": s["display_name"], "issn_l": s.get("issn_l"),
                     "issns": json.dumps(s.get("issn") or []), "oa_2yr_mean_citedness": st.get("2yr_mean_citedness"),
                     "oa_h_index": st.get("h_index")})
    v = pd.DataFrame(rows)
    v["citedness_pct"] = v["oa_2yr_mean_citedness"].rank(pct=True)
    v["sjr_best_quartile"], v["sjr"], v["sjr_year"], v["quality_source"] = None, None, None, "openalex_summary_stats"
    if sci_path:
        sj = pd.read_csv(sci_path, sep=";", dtype=str, decimal=",")
        sj["_issn"] = sj["Issn"].apply(issn_set)
        idx = {}
        for _, r in sj.iterrows():
            for i in r["_issn"]:
                idx[i] = r
        for k, row in v.iterrows():
            hit = next((idx[i] for i in issn_set(" ".join(json.loads(row["issns"])) + " " + str(row["issn_l"])) if i in idx), None)
            if hit is not None:
                v.loc[k, ["sjr_best_quartile", "sjr", "sjr_year", "quality_source"]] = [hit["SJR Best Quartile"], hit["SJR"], sci_year, "scimago"]
    v.to_parquet(CORPUS / "venues.parquet", index=False)
    print(f"venues={len(v)} scimago_matched={(v.quality_source == 'scimago').sum()} (csv={sci_path}); rest use OpenAlex fallback")
    return 0


if __name__ == "__main__":
    sys.exit(main())
