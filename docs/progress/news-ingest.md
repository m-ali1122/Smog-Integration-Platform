STATUS: DONE (stage 1 only)

DONE:
- scripts/50_news_ingest.py -> news/articles.parquet (53,406 articles), bad_files.csv, bad_rows.csv, dedup_log.csv, ingest_report.json
- news/make_profile.py -> news/PROFILE.md
- tests/test_news_ingest.py (5 pass)
- news/CONTRACT.md: added sections, date_source, body_clean columns

COUNTS: 7,551 files ok (0 bad), 54,827 rows (0 bad), 1,409 URL dups, 12 body dups, 53,406 kept. Runtime ~7 s full rebuild.

NEXT: stage 2 (relevance) after docs/REUSE.md survey.

ISSUES:
- CreationDate always equals the folder date (0 mismatches), so it is not an independent date check; it may be scrape date, not publication date. Check against the date in the "Published in ..." line.
- Section is not a topical signal (smog items appear in sports/back/karachi sections); Category column is not kept.
- 7-col files (no Pic_url) from 2025-04-26; Pic_url is not carried into the parquet.
- Many "duplicates" are same URL on different days in the same section (1,409 dropped, only 4 articles span >1 section).
