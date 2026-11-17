#!/usr/bin/env python
"""Acquire PDFs through legal channels only (CENTRAL.md 1.6). See corpus/CONTRACT.md."""
from __future__ import annotations

import argparse
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd

from lib import paths
from lib.fetchlib import Http, norm_doi, norm_id
from lib.fetcher import Manifest, is_transient_row, process_paper, s2_prefetch


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--input", required=True, help="csv or parquet with openalex_id, doi, title, primary_bucket, best_oa_pdf_url, oa_urls")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--retry-failed", action="store_true", help="re-try cached dead URLs and previously failed/paywalled ids")
    ap.add_argument("--retry-transient", action="store_true",
                    help="re-attempt only manifest rows whose reason starts with 'transient:', that failed with http_5xx/timeout, "
                         "or that were wrongly recorded with an http_429/503 reason; they leave the paywalled list")
    ap.add_argument("--no-s2-prefetch", dest="s2_prefetch", action="store_false", help="skip the batched Semantic Scholar prefetch")
    ap.add_argument("--pdf-root", type=Path, default=paths.CORPUS_PDFS)
    ap.add_argument("--corpus", type=Path, default=paths.CORPUS, help="dir holding manifest.csv, paywalled_request_list.csv, raw/fetch")
    a = ap.parse_args()

    df = pd.read_parquet(a.input) if a.input.endswith(".parquet") else pd.read_csv(a.input, dtype=str, keep_default_na=False)
    df = df.drop_duplicates("openalex_id")
    rows = [{k: (None if (isinstance(v, float) and v != v) else v) for k, v in r.items()} for r in df.to_dict("records")]
    cache_dir = a.corpus / "raw" / "fetch"
    cache_dir.mkdir(parents=True, exist_ok=True)
    a.pdf_root.mkdir(parents=True, exist_ok=True)
    man = Manifest(a.corpus / "manifest.csv", a.corpus / "paywalled_request_list.csv")
    done = man.latest()
    if a.retry_transient:
        todo = [r for r in rows if is_transient_row(done.get(norm_id(r["openalex_id"]), {}))]
        man.remove_paywalled([norm_id(r["openalex_id"]) for r in todo])
    else:
        todo = [r for r in rows if done.get(norm_id(r["openalex_id"]), {}).get("status") != "ok"]
    if a.limit:
        todo = todo[: a.limit]
    print(f"{len(rows)} input, {len(rows) - len([r for r in rows if r in todo])} already ok/skipped, {len(todo)} to try", flush=True)
    http = Http()
    s2_dir = a.corpus / "raw" / "s2"
    if a.s2_prefetch:
        n = s2_prefetch(http, [norm_doi(r.get("doi")) for r in todo], s2_dir)
        print(f"semantic scholar batch prefetch: {n} DOIs cached under {s2_dir}", flush=True)
    res = []
    with ThreadPoolExecutor(a.workers) as ex:
        futs = {ex.submit(process_paper, http, man, r, a.pdf_root, cache_dir, a.retry_failed, s2_dir): r for r in todo}
        for i, f in enumerate(as_completed(futs), 1):
            try:
                o = f.result()
            except Exception as e:  # logged and counted, never silent
                r = futs[f]
                print(f"ERROR {r['openalex_id']}: {type(e).__name__}: {e}", file=sys.stderr)
                res.append({"status": "error", "failure_reason": type(e).__name__, "source_kind": ""})
                continue
            res.append(o)
            print(f"[{i}/{len(todo)}] {o['openalex_id']} {o['status']} {o['source_kind']} {o['failure_reason']}", flush=True)
    man.compact()
    print("status:", dict(Counter(o["status"] for o in res)))
    print("source:", dict(Counter(o["source_kind"] for o in res if o["status"] == "ok")))
    print("reasons:", dict(Counter(x for o in res if o["status"] != "ok" for x in (o["failure_reason"] or "").split(";") if x)))


if __name__ == "__main__":
    main()
