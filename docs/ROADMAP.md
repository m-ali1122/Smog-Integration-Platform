# Roadmap (see CENTRAL.md §8)

Status as of 2026-11-30. Figures are in kg/out/KG-REPORT.md and data/DATA_REPORT.md.

1. Corpus: harvest (OpenAlex), venue quality, score, judge, select, acquire, text.   DONE
   8,706 candidates → 7,048 selected → 2,303 open-access PDFs with text. 189 Pakistan papers are still paywalled
   (corpus/pakistan_priority_request_list.csv). SCImago quartiles are not used yet (OpenAlex citedness fallback).
2. Extraction + ontology: claims with verbatim quotes; SOURCES.md verified; term_map.csv.   DONE for 246 papers
   1,360 claims, all quotes verified. 460 of 548 concepts are not yet mapped to an external ontology term.
3. KG + literature causal edges, weighted (causal/ A).   DONE
   771 edges, 10 of them rule edges; weighting from decision 0005. scripts/61_literature_edges.py writes
   causal/literature_edges.parquet and kg/out/edges.parquet.
4. Data layer: OpenAQ ground truth, Open-Meteo weather and ensembles, CAMS, FIRMS, TROPOMI, calendars.   PARTLY DONE
   Keyless sources done for 18 places (ERA5, CAMS, AirNow PM2.5, FIRMS). Still to do: OpenAQ, TROPOMI and Earthdata (need
   API keys, see docs/decisions/OPEN.md), calendars, and PCMCI+ data-discovered chains (causal/ B).   <- NEXT
5. News: ingest NAaaS Express Tribune → relevance → events → corroboration → news_daily.   STAGE 1 DONE
   53,406 articles ingested and deduplicated. Relevance, events and corroboration still to do.
6. Forecast H1/H2/H3 + benchmarks ablation matrix.   NOT STARTED
7. Viewer/API on port 8810 (reuse dkgview / CHIP_pitch).   DONE (2026-11-18)
   FastAPI backend + React frontend: 3D pitch page, KG explorer, evidence, papers, data, SPARQL.
