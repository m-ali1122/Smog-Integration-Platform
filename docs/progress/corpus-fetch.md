# corpus-fetch progress
STATUS: DONE (closed 2026-11-30; this log stopped being updated after the full run)

FINAL (from corpus/manifest.csv, 2026-11-30): 7,048 papers attempted: ok 2,303, paywalled 4,152, failed 593.
Text extracted for every ok PDF. 4 Supplementary-Information PDFs were caught and replaced or failed later (docs/CHANGELOG.md 2026-11-05).
Paywalled papers are listed in corpus/paywalled_request_list.csv; the 189 Pakistan papers among them are in
corpus/pakistan_priority_request_list.csv.
The log below is the original working record, kept unchanged.

---


DONE:
- lib/fetchlib.py (http, rate limit per host, validation, HTML pdf-link parsing), lib/fetcher.py (sources, manifest)
- scripts/20_fetch_pdfs.py, 21_extract_text.py, 22_import_local_pdfs.py; tests/test_fetch.py (14 tests pass incl. all required rejections)
- Sources: input/OpenAlex locations -> Semantic Scholar -> Europe PMC -> arXiv -> CORE/Elsevier/Springer (only with keys) -> phase 2: HAL, Zenodo, EarthArXiv (OSF API), ESSOAr (Crossref essoar DOI -> landing page), repository landing pages (citation_pdf_url) -> paywalled
- CONTRACT.md updated (acquisition order, source_kind enum incl. manual_import, script 22, manual_lookup_hint)

NEXT: run on corpus/selected.csv when it exists; run 21 on ok PDFs.

ISSUES:
- BASE API needs IP registration: skipped. OA.mg needs a key: skipped. Unpaywall skipped (needs email, forbidden for now).
- No API keys set (CORE/ELSEVIER/SPRINGER): keyed sources untested.
- Publisher hosts (ScienceDirect, many Springer non-OA, Wiley) answer 403/HTML: treated as paywalled, no bypass.
- manifest.csv is append-only during a run, compacted (last row per id wins, sorted) at the end of a run.

SAMPLE RESULT (26 OpenAlex works, Elsevier/Springer, in scratchpad corp dir): ok 13 (publisher_oa 12, repository 1), paywalled 11, failed 2 (http_500, timeout). 54 MB. Text extraction on the 13: 0 failures, 2533 control chars stripped.
Run plan for selected.csv: `.venv/bin/python scripts/20_fetch_pdfs.py --input corpus/selected.csv --workers 4`, then `scripts/21_extract_text.py`. Report core/extended separately by joining manifest with selected.csv `tier`.
Note: tests/test_corpus_scoring.py::test_extended_tier_... fails (not mine).

FIX 2026-11-04 (rate-limit misclassification): HTTP 429/503/5xx, timeouts, connection errors are transient. Http retries 3x with
backoff (Retry-After honoured, cap 60 s) and a host-wide penalty so 4 workers do not stampede Semantic Scholar (1.1 s gap shared).
Still failing and no source ok -> status `failed`, reason `transient:<source>_<code>` (never `paywalled`, never cached as dead URL).
`--retry-transient` re-attempts those rows plus legacy rows with http_429/503 in the reason, and removes them from
paywalled_request_list.csv / paywalled_dois.txt. Semantic Scholar is now a fallback after OpenAlex/input locations fail; the script
prefetches it in batches of 200 DOIs (POST /paper/batch) into corpus/raw/s2/ (`--no-s2-prefetch` to skip). Tests: 32 pass.
After restarting: run once with `--retry-transient` to repair the rows already written as paywalled with http_429.
