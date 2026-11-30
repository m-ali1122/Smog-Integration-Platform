STATUS: DONE (closed 2026-11-30; this log stopped being updated mid-task)

FINAL (from corpus/candidates.parquet and corpus/selected.csv, 2026-11-30): 8,706 candidates, 7,048 selected.
Stage B judge ran (corpus/scoring/), 1,653 papers KG-ready (rel >= 2) per docs/CHANGELOG.md 2026-11-04.
Still open from the issues below: no OpenAlex key (1), SCImago quartiles not used (3); both are in docs/decisions/OPEN.md.
The log below is the original working record, kept unchanged.

---


DONE
- corpus/queries/buckets.yaml (14 buckets, drivers/outcomes/OpenAlex strings, region lists)
- corpus/corpuslib.py (shared pure functions), scripts/10-13, tests/test_corpus_scoring.py (25 tests pass)
- Harvest page 1 (200 results) for all 1a query strings (33 jobs) + 1b strings through B11; 62 cached responses
- candidates.parquet 8,202 (1a 5,410 / 1b 2,792); scored.csv; selected.csv v1.1 (no cap, tier core/extended): 6,268 (core 550, extended 5,718)
- Rubric/decision amended for no-cap selection

NEXT
- After OpenAlex budget reset (~3.7 h after 2026-11-03 20:17 UTC), rerun: scripts/10_harvest_openalex.py --max-pages 3 --enrich ; then 11, 12, 13. Cached pages are free.
- Semantic Scholar abstract enrichment (background `--build-only --enrich`) is throttled (429); rerun it later.
- Stage B judge (subagents) to remove off-topic health/econometrics papers.
- User could drop a SCImago CSV at corpus/raw/scimago/scimagojr_<year>.csv; 11_venue_quality.py picks it up.

ISSUES
1. OpenAlex without a key: shared $0.10/day budget = ~100 list requests/day. Cannot obtain a key without sending an email (forbidden). Pages 2-3 and 1b B11 (2nd string), B12-B14 not yet fetched.
2. ~80% of Elsevier/Springer works have NO abstract in OpenAlex (publisher policy). Fallback: Semantic Scholar batch (about 40% hit rate, heavily rate limited). 50% of candidates still have null abstract, so stage A uses title only for them (lower relevance). Extra columns: abstract_source, dup_ids.
3. SCImago blocked by Cloudflare (HTTP 403). Not bypassed. venues.parquet uses OpenAlex 2yr_mean_citedness percentile among 666 candidate venues; s_venue>=8 floor then means percentile >= 0.32, not literally Q3. sjr_year empty.
4. Some bucket query strings have 6-9 boolean operators (>5). Compliant with the rate rule via the 1.1 s sleep; not trimmed.
5. Title-only stage A is a keyword match: extended tier contains off-topic health/econometrics papers (B10 mendelian randomization, B13 social media health, B14 PM10 toxicology). Stage B judge needed.
6. Wiley (non-AGU) not included in 1b; AGU lineage only.
