# kg-build progress
STATUS: DONE (2026-11-18)
DONE: scripts/60_build_kg.py, 61_literature_edges.py, 62_verify_kg.py, 63_kg_report.py; kg/kglib.py; kg/smog_kg_tbox.ttl; tests/test_kg.py (8 pass);
 decision 0005; kg/CONTRACT.md build section; stats.json; KG-REPORT.md; changelog.
COUNTS: papers 246, claims 1360, concepts 548 (88 mapped, 460 raw), datasets 718, edges 771 (10 rule), store 59.6k quads.
VERIFY: scripts/62_verify_kg.py 0 violations on all 7 checks; each check has a known-bad test.
ISSUES: 460 unmapped concepts; wind speed/BLH -> PM2.5 are candidates (agreement 71% / 55%); author-overlap rule not applied (no author data); pyoxigraph pinned in requirements.txt.
NEXT: orchestrator: decide whether to map unmapped labels (ontology/extraction), re-run 60 -> 63 afterwards.
