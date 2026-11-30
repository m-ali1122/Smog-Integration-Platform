# Smog-KG

A **causal, weighted, verifiable knowledge graph** of the climate and environmental drivers of smog, built from
research papers and open data. Every edge in the graph traces back to a paper, a page and a verbatim quote.
The goal is probabilistic smog forecasts at three horizons (3–5, 7–10 and 10–15 days). The scope is global, with
Pakistan (Lahore and the Punjab smog season) as the place it is tested in depth.

![Pitch page](app/frontend/screenshots/pitch-1440.png)

## Status (2026-11-30)

| Stage | Folder | Status |
|---|---|---|
| 1. Corpus: harvest, score, select, fetch papers | `corpus/` | **Done.** 8,706 candidates → 7,048 selected → 2,303 legal open-access PDFs with text |
| 2. Extraction + ontology mapping | `extraction/`, `ontology/` | **Done for 246 papers.** 1,360 claims, each with a verbatim quote checked against the PDF page |
| 3. Knowledge graph + literature edges | `kg/` | **Done.** 548 concepts, 771 weighted edges (10 meet the "rule" threshold), all integrity checks pass |
| 4. Data layer | `data/` | **Done (keyless sources).** ERA5 weather, CAMS air quality, US State Dept PM2.5, NASA FIRMS fires for 18 places |
| 5. News | `news/` | **Stage 1 done.** 53,406 Express Tribune articles ingested and deduplicated (2023-01 to 2025-07) |
| 6. Causal discovery from data (PCMCI+) | `causal/` | Planned |
| 7. Forecast models and benchmarks | `forecast/`, `benchmarks/` | Planned. No forecast numbers exist yet |
| 8. Platform: API + web app | `app/` | **Done.** FastAPI backend and React frontend (3D pitch page, KG explorer, evidence, papers, data, SPARQL) |

Current figures are in [`kg/out/KG-REPORT.md`](kg/out/KG-REPORT.md) and [`data/DATA_REPORT.md`](data/DATA_REPORT.md).

## Quick start

Requirements: Python 3.12, Node 18 (the frontend uses Vite 5).

```bash
git clone https://github.com/m-ali1122/Smog-Integration-Platform.git
cd Smog-Integration-Platform
python3.12 -m venv .venv
.venv/bin/pip install -r requirements.txt

.venv/bin/python -m pytest tests/        # run the test suite
bash scripts/run_app.sh                  # builds the frontend once, then serves API + app on http://localhost:8810
```

`scripts/serve_public.sh` shares the same port through an ngrok tunnel (ngrok must be installed and logged in).

For frontend development, run `npm install && npm run dev` in `app/frontend/` (port 5173, which proxies `/api` to 8810).

## What is in git, and what is not

The repository holds the code, the documentation, the per-paper extractions and the built outputs the app needs
(`kg/out/*.parquet`, `kg/out/smog-kg.nq`, `data/derived/*`). These are **not** in git, because of size or
licence:

| Not in git | Size | How to get it back |
|---|---|---|
| `corpus/pdfs/`, `corpus/text/` | ~13 GB | `scripts/20_fetch_pdfs.py --input corpus/selected.csv`, then `scripts/21_extract_text.py`. The list of papers and their sources is in `corpus/manifest.csv`. Publisher PDFs cannot be redistributed. |
| `corpus/raw/`, `data/raw/`, `data/cache/`, `ontology/cache/` | ~450 MB | The fetch scripts recreate them (they cache every network call). Without `ontology/cache/` the two IRI tests in `tests/test_term_map.py` are skipped |
| `news/articles.parquet` | 150 MB | `scripts/50_news_ingest.py` from the NAaaS news scrape (not public) |
| `data/derived/weather_hourly.parquet` | 24 MB | `scripts/40_fetch_openmeteo.py`, then `scripts/44_build_derived.py` |
| `kg/out/store/` (pyoxigraph database) | — | `scripts/60_build_kg.py`. Without it the app loads `kg/out/smog-kg.nq` instead |

Without the PDFs the app still works, but the "open PDF at page N" links return 404.

## Pipeline

The scripts are numbered in pipeline order. Each one is idempotent and resumable, and has `--help`.

| Scripts | Stage |
|---|---|
| `10`–`14` | Harvest from OpenAlex, venue quality, scoring, selection, manual judgements |
| `20`–`22` | Fetch open-access PDFs, extract page-indexed text, import local PDFs |
| `30`–`37` | Extraction prep, quote checker, pilot report, label normalisation, ontology lookup (OLS), gap inventory |
| `40`–`47` | Places, weather/air-quality/fire fetchers, variables from papers, derived tables, AQ classes, data report |
| `50` | News ingest |
| `60`–`63` | Build the KG, literature edges, verify, report (always run in this order) |

## Documentation map

| File | What it covers |
|---|---|
| [`CENTRAL.md`](CENTRAL.md) | Project rules: sourcing, traceability, legal acquisition, coding style, how to change things. Written for the agents that build the project, but it is the best full description. |
| `<folder>/CONTRACT.md` | Each stage's inputs, outputs, columns and rules. [`app/CONTRACT.md`](app/CONTRACT.md) has the full API. |
| [`docs/decisions/`](docs/decisions/) | Decision records (scoring rubric, legal acquisition, horizons, ontology stack, edge weighting) and [`OPEN.md`](docs/decisions/OPEN.md) for open questions |
| [`docs/CHANGELOG.md`](docs/CHANGELOG.md) | What changed, when and why |
| [`docs/ROADMAP.md`](docs/ROADMAP.md) | Phases and what comes next |
| [`docs/progress/`](docs/progress/) | Per-task work logs |
| [`docs/REUSE.md`](docs/REUSE.md) | What was reused from the author's earlier projects and from open-source libraries |

## Principles

- **Nothing is assumed.** Every link, lag, threshold and weight cites a paper (DOI + page + quote), a standard or a
  dataset. Anything else is a named design choice with a decision record.
- **Only credible external ontologies** (ENVO, ChEBI, CF, RO, ECO, SOSA, PROV …), plus a thin `smog:` extension
  for terms that none of them has.
- **Honest wording.** Edges supported by data are "data-supported", never "proven". News is a weak signal until it is corroborated.
- **Legal acquisition only.** Open-access copies or official publisher APIs. No shadow libraries.

## Licence

The code and documentation are released under the [MIT licence](LICENSE). The data sources keep their own
licences (listed in [`data/SOURCES.md`](data/SOURCES.md)). PyMuPDF, which this project uses, is AGPL-3.0, and tigramite
(GPL-3.0) is planned for the PCMCI+ stage. See [`docs/decisions/OPEN.md`](docs/decisions/OPEN.md).
