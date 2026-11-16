# corpus/ contract — discover, score and acquire papers (Phase 1)

Inherits `CENTRAL.md`. Owner: corpus workers. Output consumers: `extraction/`, `causal/`, the viewer.

## Goal

Several hundred high-quality papers on how weather, climate and emissions drive smog / PM2.5 / haze episodes.
Global in scope, with Pakistan / Lahore / the Indo-Gangetic Plain (IGP) covered as densely as the literature
allows. Every paper is scored by a transparent rubric (`scoring/RUBRIC.md`, decision 0001), so the user can
audit why it is in or out.

## Venue scope

- **Phase 1a (priority):** journals published by **Springer / Springer Nature / Nature Portfolio / BMC** and
  **Elsevier**.
- **Phase 1b:** other top venues in the field: Copernicus (ACP, AMT, ESSD), ACS (ES&T, ES&T Letters), AGU/Wiley
  (JGR-Atmospheres, GRL), PNAS, AMS (BAMS, JAMC), IOP (ERL).
- Venue quality is **not our opinion**. It comes from SCImago Journal Rank (SJR quartile in the journal's
  best-matching subject category, downloaded CSV, year recorded) and OpenAlex source stats
  (`summary_stats.2yr_mean_citedness`, `h_index`). Store the SCImago CSV in `raw/scimago/` with its download date.

## Topic buckets (`queries/buckets.yaml` is the source of truth)

| id | bucket |
|---|---|
| B01 | Meteorology → PM: boundary-layer height, temperature inversion, wind, humidity, temperature, stagnation, ventilation |
| B02 | Precipitation, wet deposition, washout |
| B03 | Winter fog–haze / smog episodes, visibility |
| B04 | Biomass, crop-residue and forest/wild fires, smoke |
| B05 | Anthropogenic emissions: brick kilns, traffic, industry, coal/power, residential heating, fireworks/festivals |
| B06 | Long-range / transboundary transport, back-trajectories |
| B07 | Secondary aerosol and photochemical smog (O3, NOx, VOC, nitrate/sulfate, RH-driven chemistry) |
| B08 | Climate change and large-scale circulation (ENSO, western disturbances, monsoon, stagnation trends) |
| B09 | Forecasting PM/AQI: statistical, ML, chemical-transport model evaluation |
| B10 | Causal discovery / causal inference applied to air quality (PCMCI, CCM, Granger, DAGs) |
| B11 | Satellite remote sensing of aerosols / air quality (AOD, TROPOMI, fire detection) |
| B12 | Pakistan / Lahore / IGP-specific studies (overlaps others; tag, don't duplicate) |
| B13 | News / social media / text as air-quality or fire signals (any venue; feeds `news/`) |
| B14 | Dust storms and mineral dust |

A paper may carry several buckets. Its `primary_bucket` is the one with the highest match score, and it decides
the PDF folder.

## Pipeline and files (binding)

| Step | Script | Output |
|---|---|---|
| harvest | `scripts/10_harvest_openalex.py` | `corpus/raw/openalex/<sha1(query+page)>.json` (cache), `corpus/candidates.parquet` |
| venue quality | `scripts/11_venue_quality.py` | `corpus/raw/scimago/scimagojr_<year>.csv`, `corpus/venues.parquet` |
| score | `scripts/12_score.py` | `corpus/scoring/scored.csv` |
| relevance judge | subagent batches | `corpus/scoring/judgements/<batch>.jsonl` |
| select | `scripts/13_select.py` | `corpus/selected.csv` |
| acquire | `scripts/20_fetch_pdfs.py` | `corpus/pdfs/<primary_bucket>/<openalex_id>.pdf`, `corpus/manifest.csv`, `corpus/paywalled_request_list.csv` |
| import | `scripts/22_import_local_pdfs.py` | PDFs a human obtained through library access, dropped in `corpus/inbox/`, are matched (DOI in first 2 pages, else title fuzzy ≥ 0.85, unique best), validated like fetched PDFs, moved to `corpus/pdfs/<bucket>/<id>.pdf`, added to the manifest with `source_kind=manual_import`, `version=unknown`, and dropped from the paywalled list; rejects go to `corpus/inbox/unmatched/` with `reasons.log` |
| text | `scripts/21_extract_text.py` | `corpus/text/<openalex_id>.jsonl` (one JSON per page: `page`, `text`) |

### `candidates.parquet` columns

`openalex_id, doi, title, abstract, year, publication_date, type, is_review (bool), is_retracted (bool),
language, venue_id, venue_name, publisher, host_org, issn_l, phase (1a|1b), cited_by_count, fwci,
citation_pct (OpenAlex citation_normalized_percentile.value), oa_status, best_oa_pdf_url, oa_urls (JSON list),
buckets (JSON list), bucket_hits (JSON {bucket: [matched terms]}), primary_bucket, region_tags (JSON list),
first_seen_query, harvested_at`

The abstract is rebuilt from OpenAlex `abstract_inverted_index`. Keep null when absent; never invent one.

### `scored.csv` columns

`openalex_id, doi, title, year, venue_name, publisher, phase, primary_bucket, s_venue, s_impact, s_relevance,
s_region, s_method, s_recency, total, rank_overall, rank_in_bucket, selected, reason`

### `manifest.csv` columns

`openalex_id, doi, title, primary_bucket, status (ok|paywalled|failed|pending), pdf_path, sha256, bytes, pages,
source_url, source_kind (publisher_oa|repository|pmc|arxiv|semantic_scholar|core|tdm_api|manual_import; HAL, Zenodo, EarthArXiv, ESSOAr and institutional repos are all `repository`), version
(published|accepted|submitted|unknown), license, fetched_at, failure_reason`

## Rules

- Exclude `is_retracted`, and exclude non-English papers in phase 1 (mark them, don't drop them from candidates).
- Exclude `type` other than article/review. Reviews are kept and flagged `is_review`. They are great for chain
  discovery but **don't count as independent evidence** in `causal/`.
- Deduplicate by DOI, then by normalised title + year (preprint vs published → keep the published one, and
  record the other's id).
- **A PDF counts as acquired only if** it starts with `%PDF`, has ≥ 3 pages, extracts text, and its first two
  pages contain most of the title words (fuzzy ≥ 0.8). HTML landing pages saved as `.pdf` are a known failure.
  Test for it. **Supplement-only rule (`supplement_only`):** reject a PDF whose first page is
  page-labelled "S1" or opens with a "Supplementary/Supplemental/Supporting Information/Material" heading (first
  12 lines) AND that has <= 3 main-text "Figure/Fig./Table N" references in the whole document (S-numbered ones
  don't count). SI files repeat the title and used to pass. A candidate URL that yields an SI is skipped and the
  other sources are still tried. Rejected files go to `corpus/_trash/supplement_only/` (never deleted).
- Acquisition order: OpenAlex `oa_locations[].pdf_url` → Semantic Scholar `openAccessPdf` → Europe PMC →
  arXiv → CORE (if `CORE_API_KEY` set) → publisher TDM API (if `ELSEVIER_API_KEY` / `SPRINGER_API_KEY` set) →
  extra legal free-copy sources, tried only when all of the above failed: HAL (by DOI), Zenodo records (DOI, then
  title), EarthArXiv via the OSF API (title), ESS Open Archive via Crossref `10.1002/essoar.*` (title), and
  institutional-repository landing pages from OpenAlex `oa_locations` (`citation_pdf_url` meta tag) →
  else `paywalled`. BASE and OA.mg are not used (they need registration/keys). ResearchGate, Academia.edu and
  Google Scholar are never scraped; `paywalled_request_list.csv` (plus `paywalled_dois.txt`, one DOI per line ranked by score) has a `manual_lookup_hint` column (Scholar +
  ResearchGate search URLs) so a human can request author copies. No shadow libraries, ever (CENTRAL §1.6).
- **Status semantics (transient vs definitive).** `paywalled` only when every source answered definitively (no OA
  location, HTTP 401/403, or HTML with no PDF link). HTTP 429/503/5xx, timeouts and connection errors are
  *transient*: they are retried (max 3 tries, exponential backoff honouring `Retry-After`, capped 60 s, with a
  per-host limiter shared by all workers; Semantic Scholar <= ~1 req/s in total) and, if still failing with no
  source succeeding, the row is `failed` with `failure_reason` starting `transient:` (e.g.
  `transient:s2_http_429`). Transient results are never written to the dead-URL cache (`raw/fetch/`).
  `scripts/20_fetch_pdfs.py --retry-transient` re-attempts only those rows (also legacy rows recorded with an
  `http_429`/`http_503` reason) and drops them from `paywalled_request_list.csv` / `paywalled_dois.txt`.
  Semantic Scholar is a fallback, called only when the input/OpenAlex locations failed; lookups are batched
  (`POST /graph/v1/paper/batch`, 200 DOIs per call) and cached in `corpus/raw/s2/`.
- Prefer the published version over an accepted manuscript over a preprint, and record which one you got.
- Rate limits: OpenAlex boolean queries with > 5 operators are limited to 1 req/s without a key. Use
  `OPENALEX_API_KEY` if set. Otherwise sleep ≥ 1.1 s between requests, or split queries into fewer operators.
  Cache every response.
