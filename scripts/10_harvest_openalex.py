#!/usr/bin/env python
"""Harvest candidate papers from OpenAlex into corpus/candidates.parquet.

Resumable: every response is cached in corpus/raw/openalex/<sha1>.json (key = sha1 of request URL incl. cursor).
Without an API key OpenAlex gives a small shared daily budget; the script stops cleanly when it is nearly spent
and a rerun continues (cached pages are free). Never sends an email address.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "corpus"))
from lib.paths import CORPUS, CORPUS_RAW, USER_AGENT  # noqa: E402
import corpuslib as cl  # noqa: E402

API = "https://api.openalex.org/works"
CACHE = CORPUS_RAW / "openalex"
# Publisher lineage ids verified via /publishers and by spot-checking venue names (see progress file).
PHASES = {
    "1a": {"P4310319965": "Springer Nature (incl. Springer, Nature Portfolio, BMC)", "P4310320990": "Elsevier"},
    "1b": {"P4310313756": "Copernicus", "P4310320006": "ACS", "P4310315809": "AGU", "P4310320052": "PNAS/NAS",
           "P4310320260": "AMS", "P4310320083": "IOP"},
}
SELECT = ("id,doi,title,publication_year,publication_date,type,is_retracted,language,primary_location,locations,"
          "best_oa_location,open_access,cited_by_count,fwci,citation_normalized_percentile,abstract_inverted_index")
STOP_BELOW_USD = 0.0012
MIN_SLEEP = 1.1
_last = [0.0]


class BudgetExhausted(Exception):
    pass


def cache_path(url: str) -> Path:
    return CACHE / (hashlib.sha1(url.encode()).hexdigest() + ".json")


def fetch(params: dict, sess: requests.Session, stats: dict) -> dict:
    api_key = os.environ.get("OPENALEX_API_KEY")
    url = API + "?" + urlencode(params)  # cache key excludes the api key
    p = cache_path(url)
    if p.exists():
        stats["cached"] += 1
        return json.loads(p.read_text())["response"]
    q = dict(params)
    if api_key:
        q["api_key"] = api_key
    for attempt in range(6):
        wait = MIN_SLEEP - (time.time() - _last[0])
        if wait > 0:
            time.sleep(wait)
        _last[0] = time.time()
        r = sess.get(API, params=q, headers={"User-Agent": USER_AGENT}, timeout=90)
        if r.status_code == 429 or r.status_code >= 500:
            ra = float(r.headers.get("Retry-After", 0) or 0)
            if r.status_code == 429 and (ra > 300 or "budget" in r.text.lower() or "insufficient" in r.text.lower()):
                raise BudgetExhausted(f"429 retry-after={ra} body={r.text[:200]}")
            back = max(ra, 2 ** attempt * 2)
            stats["backoff"] += 1
            print(f"  HTTP {r.status_code}, backing off {back:.0f}s", flush=True)
            time.sleep(back)
            continue
        r.raise_for_status()
        data = r.json()
        rem = r.headers.get("x-ratelimit-remaining-usd")
        stats["network"] += 1
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps({"url": url, "fetched_at": datetime.now(timezone.utc).isoformat(), "response": data}))
        if rem is not None and not api_key and float(rem) < STOP_BELOW_USD:
            stats["stop_after"] = True
        return data
    raise RuntimeError("too many retries for " + url)


def query_jobs(buckets: list[str], phases: list[str], strings_per_bucket: int | None):
    cfg = cl.load_config()["buckets"]
    for ph in phases:
        lineage = "|".join(PHASES[ph])
        for b in buckets:
            for q in cfg[b]["openalex_queries"][:strings_per_bucket]:
                yield ph, b, q, lineage


def params_for(q: str, lineage: str, cursor: str) -> dict:
    flt = (f"title_and_abstract.search:{q},primary_location.source.host_organization_lineage:{lineage},"
           "type:article|review,from_publication_date:2000-01-01")
    return {"filter": flt, "per-page": 200, "sort": "relevance_score:desc", "select": SELECT, "cursor": cursor}


def to_row(w: dict, phase_by_lineage: dict, first_q: str) -> dict | None:
    src = (w.get("primary_location") or {}).get("source") or {}
    lineage = [x.rsplit("/", 1)[-1] for x in (src.get("host_organization_lineage") or [])]
    phase = None
    for ph, ids in phase_by_lineage.items():
        if any(i in ids for i in lineage):
            phase = ph
            break
    if phase is None:
        return None
    abstract = cl.rebuild_abstract(w.get("abstract_inverted_index"))
    oa_urls = sorted({loc["pdf_url"] for loc in (w.get("locations") or []) if loc.get("pdf_url")})
    cnp = (w.get("citation_normalized_percentile") or {}).get("value")
    return {
        "openalex_id": w["id"].rsplit("/", 1)[-1],
        "doi": cl.norm_doi(w.get("doi")),
        "title": w.get("title"),
        "abstract": abstract,
        "year": w.get("publication_year"),
        "publication_date": w.get("publication_date"),
        "type": w.get("type"),
        "is_review": w.get("type") == "review",
        "is_retracted": bool(w.get("is_retracted")),
        "language": w.get("language"),
        "venue_id": (src.get("id") or "").rsplit("/", 1)[-1] or None,
        "venue_name": src.get("display_name"),
        "publisher": src.get("host_organization_name"),
        "host_org": (src.get("host_organization") or "").rsplit("/", 1)[-1] or None,
        "issn_l": src.get("issn_l"),
        "phase": phase,
        "cited_by_count": w.get("cited_by_count"),
        "fwci": w.get("fwci"),
        "citation_pct": cnp,
        "oa_status": (w.get("open_access") or {}).get("oa_status"),
        "best_oa_pdf_url": (w.get("best_oa_location") or {}).get("pdf_url"),
        "oa_urls": json.dumps(oa_urls),
        "abstract_source": "openalex" if abstract else None,
        "first_seen_query": first_q,
        "harvested_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }


S2_CACHE = CORPUS_RAW / "semanticscholar"


def enrich_abstracts(dois: list[str], max_batches: int = 100) -> dict:
    """OpenAlex lacks abstracts for ~80% of Elsevier/Springer works (publisher policy). Fill from Semantic Scholar
    batch API (DOI only; cached per batch). Never invents: missing stays null."""
    S2_CACHE.mkdir(parents=True, exist_ok=True)
    done: set[str] = set()
    for f in S2_CACHE.glob("*.json"):
        done.update(json.loads(f.read_text())["queried"])
    todo = sorted(set(dois) - done)
    st = {"queried": 0, "batches": 0, "failed_batches": 0}
    for i in range(0, len(todo), 400):
        if st["batches"] >= max_batches:
            break
        chunk = todo[i:i + 400]
        for attempt in range(6):
            time.sleep(3)
            r = requests.post("https://api.semanticscholar.org/graph/v1/paper/batch?fields=abstract",
                              json={"ids": ["DOI:" + d for d in chunk]}, headers={"User-Agent": USER_AGENT}, timeout=120)
            if r.status_code == 429:
                time.sleep(20 * (attempt + 1))
                continue
            break
        if not r.ok:
            st["failed_batches"] += 1
            print("S2 batch failed", r.status_code, flush=True)
            continue
        res = {d: (p or {}).get("abstract") for d, p in zip(chunk, r.json())}
        key = hashlib.sha1("|".join(chunk).encode()).hexdigest()
        (S2_CACHE / f"{key}.json").write_text(json.dumps({"queried": chunk, "abstracts": {d: a for d, a in res.items() if a}}))
        st["queried"] += len(chunk)
        st["batches"] += 1
        print(f"S2 batch ok: {sum(1 for a in res.values() if a)}/{len(chunk)} abstracts", flush=True)
    return st


def s2_abstracts() -> dict[str, str]:
    out: dict[str, str] = {}
    for f in S2_CACHE.glob("*.json"):
        out.update(json.loads(f.read_text())["abstracts"])
    return out


def build_candidates(out: Path) -> dict:
    """Rebuild candidates.parquet from the cache of ALL responses (idempotent)."""
    phase_by_lineage = {ph: set(ids) for ph, ids in PHASES.items()}
    rows, raw_hits = [], 0
    for f in sorted(CACHE.glob("*.json")):
        d = json.loads(f.read_text())
        # first_seen_query: decoded from the cached URL
        from urllib.parse import parse_qs, urlparse
        flt = parse_qs(urlparse(d["url"]).query).get("filter", [""])[0]
        q = flt.split(",primary_location")[0].replace("title_and_abstract.search:", "", 1)
        bucket = next((b for b, s in cl.load_config()["buckets"].items() if q in s["openalex_queries"]), "?")
        for w in d["response"].get("results", []):
            raw_hits += 1
            r = to_row(w, phase_by_lineage, f"{bucket}:{q}")
            if r:
                rows.append(r)
    n_rows = len(rows)
    uniq = {}
    for r in rows:  # same work seen by several queries: keep first, merge nothing else
        uniq.setdefault(r["openalex_id"], r)
    deduped = cl.dedupe(list(uniq.values()))
    cols = ["openalex_id", "doi", "title", "abstract", "year", "publication_date", "type", "is_review", "is_retracted",
            "language", "venue_id", "venue_name", "publisher", "host_org", "issn_l", "phase", "cited_by_count", "fwci",
            "citation_pct", "oa_status", "best_oa_pdf_url", "oa_urls", "buckets", "bucket_hits", "primary_bucket",
            "region_tags", "first_seen_query", "harvested_at", "dup_ids", "abstract_source"]  # dup_ids, abstract_source = documented extra columns
    s2 = s2_abstracts() if S2_CACHE.exists() else {}
    n_s2 = 0
    for r in deduped:
        if not r["abstract"] and r["doi"] in s2 and s2[r["doi"]]:
            r["abstract"], r["abstract_source"] = s2[r["doi"]], "semanticscholar"
            n_s2 += 1
        hits, detail = cl.bucket_match(r["title"], r["abstract"])
        r["buckets"], r["bucket_hits"] = json.dumps(sorted(hits)), json.dumps(hits)
        r["primary_bucket"] = cl.pick_primary(detail)
        r["region_tags"] = json.dumps(cl.region_tags(r["title"], r["abstract"]))
    df = pd.DataFrame(deduped)
    if len(df):
        df["dup_ids"] = df["dup_ids"].apply(json.dumps)
        df = df[cols].sort_values("openalex_id").reset_index(drop=True)
    else:
        df = pd.DataFrame(columns=cols)
    df.to_parquet(out, index=False)
    return {"abstracts_from_s2": n_s2, "raw_hits": raw_hits, "rows_in_scope": n_rows, "unique_ids": len(uniq), "after_dedupe": len(df)}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--buckets", default="all", help="comma list e.g. B01,B03 (default all)")
    ap.add_argument("--phases", default="1a,1b")
    ap.add_argument("--max-pages", type=int, default=3, help="pages of 200 per query string (cap 600)")
    ap.add_argument("--strings", type=int, default=None, help="use only first N query strings per bucket")
    ap.add_argument("--max-requests", type=int, default=10_000, help="network request cap for this run")
    ap.add_argument("--build-only", action="store_true")
    ap.add_argument("--enrich", action="store_true", help="fill missing abstracts from Semantic Scholar (cached)")
    a = ap.parse_args()
    buckets = list(cl.load_config()["buckets"]) if a.buckets == "all" else a.buckets.split(",")
    phases = a.phases.split(",")
    stats = {"cached": 0, "network": 0, "backoff": 0, "stop_after": False}
    CACHE.mkdir(parents=True, exist_ok=True)
    if not a.build_only:
        sess = requests.Session()
        # breadth-first: page 1 of every job, then page 2 ... (so a budget stop leaves broad coverage)
        jobs = {(ph, b, q): (lineage, "*") for ph, b, q, lineage in query_jobs(buckets, phases, a.strings)}
        try:
            for page in range(1, a.max_pages + 1):
                for (ph, b, q), state in list(jobs.items()):
                    if state is None:
                        continue
                    lineage, cursor = state
                    data = fetch(params_for(q, lineage, cursor), sess, stats)
                    nxt = (data.get("meta") or {}).get("next_cursor")
                    n = len(data.get("results", []))
                    print(f"p{page} {ph} {b} n={n} total={data['meta'].get('count')} :: {q[:60]}", flush=True)
                    jobs[(ph, b, q)] = (lineage, nxt) if (nxt and n == 200 and page < a.max_pages) else None
                    if stats["network"] >= a.max_requests or stats["stop_after"]:
                        raise BudgetExhausted("request cap or low daily budget; rerun later (cache is kept)")
        except (BudgetExhausted, RuntimeError, requests.RequestException) as e:
            print("STOPPED:", e, flush=True)
    summary = build_candidates(CORPUS / "candidates.parquet")
    if a.enrich:
        df = pd.read_parquet(CORPUS / "candidates.parquet")
        need = df[df.abstract.isna() & df.doi.notna()].doi.tolist()
        print("enrich:", enrich_abstracts(need), flush=True)
        summary = build_candidates(CORPUS / "candidates.parquet")
    print(json.dumps({**stats, **summary}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
