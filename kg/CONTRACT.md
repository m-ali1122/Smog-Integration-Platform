# kg/ contract — RDF knowledge graph

Inherits `CENTRAL.md`. The engine is **pyoxigraph** (not rdflib, which is too slow; see the dengue KG). Load the ABox and
TBox together. Use `skos:prefLabel` for display.

- Namespaces: terms `https://smog-kg.local/ns/` (`smog:`), instances `https://smog-kg.local/id/`, named graphs
  `https://smog-kg.local/graph/<source-id>` (one named graph per paper, dataset, news source or rule set).
  Query with `use_default_graph_as_union=True`.
- Each claim is a reified node (nanopublication pattern: assertion / provenance / pubinfo) linking cause → effect
  with an RO causal predicate. Provenance points to `paper + page + quote`, `dataset + row`, or `news article URL`.
- Aggregated causal edges (from `causal/`) are separate nodes that `prov:wasDerivedFrom` their supporting claims
  and carry weight components.
- Integrity checks live in `scripts/3x_verify_kg.py`, each with a known-bad test (CENTRAL §4). The required
  minimum: every edge has provenance; every quote verifies; every IRI is in an allowed namespace; no dangling
  nodes; no observation with two `phenomenonTime`s (the pair formulation catches this, `GROUP BY` doesn't).
- Reuse `dkgtrace`/`dkgview` from the dengue KG through `vendor/`.

## Build details (added 2026-11-18 by the KG worker; scripts/60-63, decision 0005)
- Pipeline: `60_build_kg.py` (tables + store) -> `61_literature_edges.py` (edges, claims.edge_id, edge nodes) ->
  `62_verify_kg.py` (integrity) -> `63_kg_report.py` (stats.json, KG-REPORT.md). Always run in that order (60 rebuilds the store).
- Named graphs: `graph/paper/<W…>` (paper, its datasets, its claims and the assertion triple), `graph/concepts`,
  `graph/rules/literature` (edges), `graph/tbox/<name>` (imported vocabularies; exempt from the IRI-namespace check).
- Instances: `id/paper/W…`, `id/claim/W…_c1`, `id/concept/<slug>`, `id/dataset/W…_d1`, `id/edge/e-<sha1[:12]>`.
- Signed predicates follow decision 0004: `smog:positivelyInfluences` / `smog:negativelyInfluences` (subPropertyOf RO_0002566,
  closeMatch RO_0002304/5), declared in `kg/smog_kg_tbox.ttl`; associated/mixed/nonlinear use RO_0002566; `no_effect` asserts
  no causal triple (the claim node still records it). `edges.ro_predicate` holds the same IRI (null for no_effect).
- Concepts: `concept_id` = slug of `term_local_label` (label_map.csv); labels sharing one external IRI are merged (none did).
  Unmapped label sides become `raw-<slug of raw_label>` concepts with `ontology_prefix='unmapped'`, no IRI. Extra concepts
  columns: `match` (SKOS match type), `mapped`.
- Concept category = majority vote of claim kind over both sides: met_variable->meteorology, emission_source->emission_source,
  pollutant->pollutant, circulation->transport, event->policy_event, other->other. `chemistry` and `health_outcome` are
  never produced (no claim kind maps to them); the UI must list only categories that have data.
- Extra columns (documented, additive): claims `magnitude_ci_low/high`; edges `ro_predicate`-adjacent weight components
  `n_support_qualified, n_nonindependent_claims, sum_quality, design_best_mean, weight_a_logcount, weight_b_grade,
  weight_c_wsum, grade_level, claim_ids`. `edges.design_mix_json` is a JSON string.
- `stats.pdf_pages_cited` = distinct (paper, page) pairs over claims and datasets.
