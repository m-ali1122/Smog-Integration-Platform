# Smog-KG literature graph: build report

Built by `scripts/60_build_kg.py` -> `61_literature_edges.py` -> `62_verify_kg.py` -> `63_kg_report.py`. Engine: pyoxigraph.

## Counts
| | n |
|---|---|
| papers | 246 |
| claims | 1360 |
| concepts | 548 |
| edges | 771 |
| rule_edges | 10 |
| datasets | 718 |
| countries | 17 |
| year_min | 2001 |
| year_max | 2026 |
| pdf_pages_cited | 1087 |
| claims with an edge | 1351 (9 self-loop claims, cause = effect concept, get none) |
| claims is_own_finding | 1121 |
| mapped concepts (ontology term) / unmapped | 88 / 460 |
| claim sides on unmapped concepts | 479 of 2720 |

Edge tiers: {'candidate': 761, 'rule': 10}. Edge directions: {'increases': 453, 'decreases': 203, 'associated': 89, 'mixed': 14, 'no_effect': 12}.
Weights: formula A (docs/decisions/0005-edge-weighting.md); GRADE-like and weighted-sum variants are stored in edges.parquet.

## Concept categories (majority vote of claim `kind`, see kg/CONTRACT.md)
| category | concepts |
|---|---|
| pollutant | 204 |
| emission_source | 115 |
| other | 75 |
| meteorology | 67 |
| transport | 50 |
| policy_event | 37 |

## Top 25 rule edges by weight
| # | cause | direction | effect | n_support | qualified (s_venue>=16) | contra | consistency | region_match | weight |
|---|---|---|---|---|---|---|---|---|---|
| 1 | COVID-19 lockdown | decreases | PM2.5 | 17 | 5 | 0 | 1.00 | 0.93 | 0.979 |
| 2 | biomass burning | increases | PM2.5 | 15 | 12 | 0 | 1.00 | 0.67 | 0.917 |
| 3 | crop residue burning | increases | PM2.5 | 14 | 10 | 1 | 0.93 | 0.87 | 0.903 |
| 4 | COVID-19 lockdown | decreases | nitrogen dioxide | 14 | 5 | 0 | 1.00 | 0.88 | 0.888 |
| 5 | residential combustion emissions | increases | PM2.5 | 10 | 9 | 0 | 1.00 | 0.67 | 0.846 |
| 6 | long-range pollutant transport | increases | PM2.5 | 9 | 7 | 0 | 1.00 | 0.78 | 0.780 |
| 7 | precipitation amount | decreases | PM2.5 | 9 | 5 | 0 | 1.00 | 0.92 | 0.777 |
| 8 | anthropogenic emissions | increases | PM2.5 | 10 | 9 | 2 | 0.83 | 0.83 | 0.724 |
| 9 | precipitation amount | decreases | aerosol | 7 | 5 | 0 | 1.00 | 0.43 | 0.641 |
| 10 | air temperature | increases | ozone | 5 | 4 | 0 | 1.00 | 0.14 | 0.509 |

Only 10 edges pass the rule threshold (>= 4 independent qualified papers and >= 75% direction agreement).

## Known gaps
- 460 of 548 concepts are unmapped raw labels (`raw-...`, no ontology IRI, almost all singletons). 479 of 2,720 claim sides use them. They form candidate edges only in practice. Mapping them is ontology/extraction work, not done here.
- Concept fragmentation: `PM2.5` (ENVO term, 449 claims) and `PM2.5 mass concentration` (CF name, 8 claims) have different external IRIs, so they are not merged (merge only on identical IRI; none existed).
- Wind speed -> PM2.5 (decreases) and boundary layer height -> PM2.5 (decreases) are candidates, not rules: direction agreement 71% (5 vs 2 papers) and 55% (6 vs 5 papers) (the literature has conflicting signs; see decision 0005).
- Concepts have no `chemistry` or `health_outcome` members: those categories cannot be derived from claim `kind` (kind has no such values).
- Author-overlap de-duplication of "independent" papers not applied (no author data in corpus/candidates.parquet).
- 9 claims with identical cause and effect concept are kept as claims but belong to no edge.
- `ontology/cache/ns_prov.ttl` contains a relative IRI (`<#>`); it was loaded leniently into the TBox graph.
- Weights are not calibrated probabilities.
