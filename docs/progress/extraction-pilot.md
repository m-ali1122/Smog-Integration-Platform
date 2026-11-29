# extraction-pilot progress
STATUS: DONE (2026-11-05)

DONE:
- Contract v2 (datasets, dataset_ids, cause_term/effect_term) in extraction/CONTRACT.md + docs/CHANGELOG.md.
- scripts/30_extract_prep.py -> extraction/pilot/input/<id>.txt (20 files, refs stripped, page numbers kept).
- scripts/31_check_claims.py + tests/test_quotes.py (13 tests incl. fabricated quote, wrong page, magnitude absent, lost minus, range-vs-negative, per-occurrence hyphenation).
- 20/20 papers extracted into extraction/papers/<id>.json: 150 claims (125 own, 25 cited), 49 dataset rows. Checker: claims 150 ok / 0 fail, datasets 49 ok / 0 fail (extraction/pilot/check_report.md).
- scripts/32_pilot_report.py -> extraction/pilot/PILOT_REPORT.md and extraction/datasets_index.csv.
- Builder scripts kept in extraction/pilot/builders/ (mk.py helper + one script per paper) for reproducibility.
- vendor/dengue_kg/ (reference copy of validate_extraction.py + ORIGIN.md explaining why the normaliser was NOT reused).

NEXT (orchestrator):
- Decide on dataset-name canonicalisation and the label gap list (PILOT_REPORT.md) before scaling to 1,653 papers.

ISSUES:
- Tables/figure-only numbers and supplement-only results cannot be quoted; text layer drops spaces/units in some PDFs.
- Dengue validator deleted every hyphen/dash (would pass a lost minus); replaced with a minus-preserving matcher.
- Checker bugs found and fixed during the pilot: "11%-17%" read as -17; global (not per-occurrence) line-break hyphen handling.
- *_term is concept-level (e.g. PM2.5 concentration -> PM2.5), 55% of cause/effect slots mapped.

COUNTS: papers 20/20; claims 150; datasets 49
