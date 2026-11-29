STATUS: DONE
DONE:
- app/backend/main.py: all contract endpoints; tables in memory at startup; GET responses memoised (LRU, 600 keys); SPARQL lru_cache.
- scripts/run_app.sh, scripts/serve_public.sh; fastapi==0.163.2 uvicorn==0.54.0 pyoxigraph==0.5.13 pinned.
- tests/test_api.py (20 tests, fixture in tests/fixtures/kg_out, built by tests/fixtures/make_kg_out_fixture.py). Full tests dir: 105 pass.
- Real kg/out (246 papers, 1360 claims, 548 concepts, 771 edges (10 rule), 718 datasets): all columns present, no mismatches.
- Server running: nohup on :8810, log app/backend/server.log. Env SMOGKG_KG_OUT overrides data dir.
TIMINGS (cold -> warm, localhost): stats 4ms/0.6ms; facets 6ms; graph(all) 88KB 6ms; claims(50) 68KB 6ms; papers 4ms;
 places 13ms; series Lahore full 1.39MB 52ms/1.3ms; standards 2ms; news 45KB 4ms; sample-chain 4ms;
 sparql COUNT 16ms, 1000-row select 10ms; pdf 3.5MB 13ms.
ISSUES:
- Only 10 rule edges, all length 1 to PM2.5 (+2 other). /api/sample-chain cannot give rule-only paths of length 2-3, so ranking is:
  length>=2 all-rule, then length>=2 using candidate edges (n_support>=3), then single rule edges. Each edge carries its tier.
  Shape: {paths:[{score, nodes:[{id,label,category,iri}], edges:[{id,source,target,direction,weight,tier,n_support}]}]}
- /api/graph adds extra key total_edges. /api/graph focus uses concept ids like 'pm2-5' (hyphen slug).
- SPARQL timeout: Python thread cannot be killed; the HTTP call returns 504 at 10 s but the query may keep running.
- News data covers 2023-01-01..2025-07-06 only.
