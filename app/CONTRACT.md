# app/ contract — Smog-KG platform (backend API + frontend)

Inherits `CENTRAL.md`. Decided by the orchestrator 2026-11-18. The user's brief: "the research done so far is
enough; turn it into a backend, a clean frontend with a 3D pitch page, and a platform with KG filtering".
**No new research, no new extraction, no forecast model** in this phase. The pitch may name forecasting as the
next step, but must never show a forecast number that no model produced (CENTRAL §1.5).

## Layout and ports
- `kg/out/` — built by `scripts/60_build_kg.py` + `scripts/61_literature_edges.py` (owner: KG worker). Tables below.
- `app/backend/` — FastAPI (`app/backend/main.py`), port **8810**. It serves `/api/*` and the built frontend
  (`app/frontend/dist`) with SPA fallback, so one `ngrok http 8810` link shares everything.
- `app/frontend/` — Vite 5 + React 18 + TypeScript + Tailwind. Node is v18 (do not use Vite 7 / packages that need
  Node 20). Dev server 5173 proxies `/api` to 8810.
- Run: `bash scripts/run_app.sh` (builds the frontend if `dist` is missing, starts uvicorn on 8810).

## Tables in kg/out/ (binding; producers may add columns, never rename/drop)
Lists are stored as Python lists in parquet (pyarrow list<string>).

`papers.parquet`: paper_id (OpenAlex W…), doi, title, year, venue_name, publisher, cited_by_count, fwci,
sjr_best_quartile, is_review, region_tags (list), pdf_relpath (relative to project root, null if none),
n_pages, n_claims, n_datasets.

`claims.parquet`: claim_id, paper_id, cause_label, cause_kind, effect_label, effect_kind, cause_concept_id,
effect_concept_id, edge_id, direction, lag_json, magnitude_value, magnitude_unit, magnitude_metric, levels_json,
condition, region_label, country_iso3, lat, lon, period_from, period_to, study_design, evidence_eco, page, quote,
is_own_finding, dataset_ids (list), source_groups (list, from the claim's datasets; empty if none),
dataset_names (list), year (of the paper).

`concepts.parquet`: concept_id (lowercase slug), label (plain name), external_iri, external_label,
ontology_prefix (envo/chebi/cf/…/smog), category (one of: meteorology, emission_source, pollutant, chemistry,
transport, policy_event, health_outcome, other — derived from claim `kind`s, majority vote), n_claims, n_papers.

`edges.parquet`: edge_id, cause_concept_id, effect_concept_id, direction, ro_predicate (IRI), n_claims,
n_support (independent papers with is_own_finding), n_contra, n_papers, mean_venue, mean_impact,
design_mix_json, region_match, consistency, weight (0..1), tier ('rule' | 'candidate'), countries (list),
source_groups (list), year_min, year_max.

`datasets.parquet`: paper_id, dataset_id, name, provider, kind, source_group, spatial, t_from, t_to,
resolution, page, quote.

`kg/out/store/` pyoxigraph store (ABox + TBox, named graph per paper), `kg/out/smog-kg.nq` dump,
`kg/out/KG-REPORT.md`, `kg/out/stats.json`.

## API (binding shapes; all GET unless stated, JSON)
Common claim filters (query params, all optional, comma-separated multi-values): `source_group`, `study_design`,
`direction`, `country`, `category` (matches cause or effect concept category), `tier`, `year_from`, `year_to`,
`min_papers` (edge n_support ≥), `q` (text search over labels/quotes), `own_only` (bool).

- `/api/health` → {ok, schema_version}
- `/api/stats` → {papers, claims, concepts, edges, rule_edges, datasets, places, news_articles, pdf_pages_cited,
  countries, year_min, year_max}
- `/api/facets?<filters>` → {source_group:[{value,label,count}], study_design:[…], direction:[…], country:[…],
  category:[…], tier:[…], year:{min,max}}
- `/api/graph?<filters>&focus=<concept_id>&depth=1|2&limit=<max edges, default 300>` →
  {nodes:[{id,label,category,iri,n_claims,n_papers}], edges:[{id,source,target,direction,weight,tier,n_support,
  n_claims_filtered}]}. Edges are grouped from the filtered claims; weight/tier are the global edge values.
- `/api/edge/{edge_id}` → {edge (all columns, design_mix parsed), cause: concept, effect: concept,
  claims:[claim + {paper_title, venue_name, year, doi, pdf_url}]}
- `/api/concept/{concept_id}` → {concept, out_edges:[…], in_edges:[…]}
- `/api/claims?<filters>&limit=50&offset=0&sort=` → {total, items:[claim + paper_title, venue_name, pdf_url]}
- `/api/papers?q=&<filters>&limit&offset` → {total, items:[paper]}
- `/api/paper/{paper_id}` → {paper, claims:[…], datasets:[…], pdf_url}
- `/api/pdf/{paper_id}` → the PDF file (FileResponse, application/pdf). Frontend links `/api/pdf/W…#page=N`.
- `/api/places` → [{place_id, name, country_iso3, lat, lon, role, has_ground_truth, has_cams, has_weather, has_fire}]
- `/api/series?place_id=&from=&to=` → {place, rows:[{date, pm25_ground, pm25_cams, pm10_cams, no2_cams, aod550,
  blh_mean_m, wind10m_mean_ms, t2m_mean_c, rh2m_mean_pct, precip_sum_mm, fire_count_100km, frp_sum_mw_100km}],
  sources:{column: source_id}}
- `/api/standards` → rows of data/derived/aq_classes.csv
- `/api/news/smog-mentions?from=&to=` → {rows:[{date, n_articles, n_smog}], note} (raw counts of Express Tribune
  articles whose title/body mentions smog; labelled a raw signal, not an event count)
- `/api/sample-chain` → a few strongest rule-edge paths ending at PM2.5/smog, for the pitch page
- `POST /api/sparql` body {query} → SELECT/ASK only (reject UPDATE/LOAD/etc.), 10 s timeout, max 1000 rows.

## UI rules (from the user's earlier projects)
- Plain name first, jargon in brackets ("Boundary layer height (BLH)"). Credit the external ontologies
  (ENVO, ChEBI, CF, RO, ECO, SOSA, PROV) — never call them "ours".
- Every edge and claim clicks through to paper + page + verbatim quote + PDF.
- No debug/red/"synthetic" banners; panels collapsible; dropdowns list only values that have data.
- Honest wording: "evidence from N independent papers", "data-supported" never "proven".
