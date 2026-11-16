# news/ contract — news ingestion → events → weighted evidence

Inherits `CENTRAL.md`. Reuse first: NAaaS `graph-research-core` (entity extraction, normalisation, resolution, SVO
relations, embeddings). Copy into `vendor/naaas/` with ORIGIN.md; never edit NAaaS in place.

## Inputs

- `~/Desktop/NAaaS/scrapped_data/Scrapped News/<YYYY>/<YYYY-MM-DD>/<section>.csv`: Express Tribune,
  2023-01-01 → 2025-07-06, sections back/balochistan/business/front/international/national/sports. Columns:
  `Unnamed: 0, Header, Summary, Detail, Link, Category, CreationDate, Pic_url`. Read-only.
- Later: more outlets (Dawn, The News, Geo, international wires), through a pluggable `sources.yaml` with a
  per-source reliability prior and its citation (e.g. published media-reliability studies). The prior is a
  decision record, never a guess.

## Stages and files

1. `scripts/50_news_ingest.py` → `news/articles.parquet`: `article_id (sha1 of canonical URL), outlet, url,
   section, published_date, title, summary, body, body_sha1, source_file, source_row`.
   Deduplicate exact URL and body duplicates.
   **Columns added 2026-11 (stage 1, documented here per CENTRAL §5.4):** `sections` (list[str], every section the
   article appeared in; `section` = first seen), `date_source` (`CreationDate` | `folder`), `body_clean` (body with
   trailing "Published in The Express Tribune, <date>" / "Like ... on Facebook" lines stripped; `body` untouched).
   `url` is the canonical URL (https, host lowercased without `www.`, no query/fragment/trailing slash).
   Body duplicates (sha1, body >= 50 chars) keep the first article. Side outputs: `bad_files.csv`, `bad_rows.csv`,
   `dedup_log.csv`, `ingest_report.json`, `PROFILE.md` (via `news/make_profile.py`). Input sections are not only the
   seven listed above (also azad-jamu-kashmir-gilgit, karachi, lahore, peshawar, islamabad, front-page, back-page, sport);
   from 2025-04-26 some files lack `Pic_url` (7 columns), accepted.
2. `scripts/51_news_relevance.py` → `news/relevant.parquet`: smog/air-quality/fire/emission/weather relevance,
   with the method and threshold recorded. Keyword list seeded from the corpus vocabulary, not invented.
3. `scripts/52_news_events.py` → `news/events.parquet`: `event_id, article_id, event_type (IPTC/ENVO-mapped:
   fire, crop_burning, smog_alert, school_closure, industry_shutdown, traffic_restriction, fireworks, rain,
   fog…), place_id, event_date, quote, extractor`. Each event keeps its verbatim quote.
4. `scripts/53_news_corroborate.py` → `news/event_clusters.parquet`: cluster the same real-world event across
   articles. **Independent count** = distinct outlets × distinct original stories (near-duplicate text counts
   once). Weight components: `reliability, n_independent, recency, specificity` (formula in a decision record).
5. Daily features per place: `data/derived/news_daily.parquet` for forecasting and benchmarks.

News evidence enters the KG only as dated **event observations** with provenance. It never becomes a causal
edge by itself.
