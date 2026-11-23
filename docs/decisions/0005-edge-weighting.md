# 0005 — Literature edge weighting and the rule/candidate tier
Status: accepted (KG worker, 2026-11-18; orchestrator may override). Implements `causal/CONTRACT.md` section A.

## Context
771 (cause concept, effect concept) pairs come out of 1,351 claims (9 claims have cause = effect concept and get no
edge). Each needs a weight in [0,1] that grows with independent support, venue quality, study design, consistency and
region match, and shrinks with contradiction (CENTRAL §7), with every component stored so it can be recomputed.

## Fixed by the contract (not choices)
- Independent support = distinct papers with `is_own_finding` claims; `is_review` papers and `study_design=review` claims count 0.
- Rule edge: >= 4 independent supporting papers from venues with `s_venue >= 16` (corpus/scoring/scored.csv; scale 0-25,
  SJR Q1=25, Q2=16, Q3=8: so "Q1 or Q2 venues"), and direction agreement >= 75% among papers that state a direction.
  `s_venue` exists for all 246 papers, so no fallback was needed.

## Design choices made here (no source; named as choices, CENTRAL §1.1)
1. One edge per (cause, effect) pair; `condition` does not split edges (it would fragment ~770 edges further). Heterogeneity shows up as lower consistency.
2. A paper counts once per pair; its direction is the majority of its own claims for the pair (tie -> `mixed`).
3. Edge direction = the majority signed direction (increases/decreases) among independent papers; if no paper gives a sign, `associated`.
4. "States a direction" = increases / decreases / no_effect. `mixed`, `nonlinear`, `associated` are neutral (neither support nor contradiction), because the extraction schema defines `mixed` as "sign differs by condition", which is not a contradiction of the main sign. First run counted them as contradiction (rule edges stayed at 10; wind speed -> PM2.5 consistency 0.56 vs 0.71 now).
5. `no_effect` edges never become rule edges; their `ro_predicate` is null (a causal predicate would assert the opposite).
6. Author-overlap rule ("share >= 50% of authors and the same dataset count once") is **not applied**: corpus/candidates.parquet has no author list. Logged as a known gap.
7. Per-paper quality `q = s_venue/25 * (0.5 + 0.5*d)`, d = design strength of the paper's best supporting claim: causal_method 1.0, statistical_model/ctm_model/field_campaign 0.8, satellite/observational_timeseries 0.6, other 0.4, review 0. The d values are ordinal guesses in the spirit of GRADE (study design sets the starting certainty) with no empirical calibration.
8. Evidence saturates at 8 full-quality papers (`N_CAP = 8`); region modifier floor 0.75 (a physical mechanism does not vanish outside South Asia, but a South-Asia-backed edge should rank above an equal one elsewhere).

## Options compared (all three computed for all 771 edges and stored in edges.parquet)
- **A. Log-count evidence.** `weight = min(1, ln(1+Σq)/ln(1+8)) * consistency * (0.75+0.25*region_match)`. Rationale: the weight of evidence from independent observations adds on a log scale, i.e. a log Bayes factor in the sense of Good (1950s work) and the Jeffreys/Kass-Raftery scale (Kass & Raftery 1995, JASA 90:773-795, doi:10.1080/01621459.1995.10476572), with diminishing returns; consistency multiplies in contradiction.
- **B. GRADE-like tiering.** Start level 2 (observational; GRADE rates observational evidence "low"), 3 if causal-inference or process-model designs are in the support; +1 for >= 4 qualified papers with consistency >= 0.9; -1 for consistency < 0.75; -1 for < 2 papers. Levels 1-4 map to 0.25/0.5/0.75/1.0. Framework: GRADE Working Group, Guyatt et al. BMJ 2008;336:924-926, doi:10.1136/bmj.39489.470347.AD. We reuse its logic (design start, downgrade for inconsistency/imprecision, upgrade for consistency); GRADE itself is for clinical questions, so this is an adaptation. Indirectness was not used (it would downgrade every non-South-Asia edge).
- **C. Weighted sum** (multi-criteria scoring, e.g. Belton & Stewart 2002, *Multiple Criteria Decision Analysis*): `0.35*sat(n/8)+0.20*venue/25+0.10*impact/20+0.10*design+0.10*region+0.15*consistency-0.20*contra share`. Ten free constants, no principled source.
- **D. Do nothing** (rank by n_support only): ignores quality, contradiction and region; rejected.

Measured on the 641 edges with >= 1 supporting paper (scripts/61_literature_edges.py output):
| | distinct values | Spearman vs A | top-25 overlap with A | rule edges in top 10 |
|---|---|---|---|---|
| A | 164 | 1 | 25 | 9 |
| B | 4 | 0.35 | 16 | 10 |
| C | 315 | 0.89 | 15 | 9 |
B collapses to four values (7 rule edges tie at 1.0), so it cannot rank; as a coarse certainty label it is useful and is kept as `grade_level`. C ranks nearly like A but needs ten unsourced constants and lets a contradicted edge keep a high score (contradiction only subtracts), while A multiplies by consistency.

## Decision
`weight` = formula A. B (`grade_level`, `weight_b_grade`) and C (`weight_c_wsum`) are stored beside it for audit. Tier = rule/candidate by the contract threshold (formula-independent). Result: 10 rule edges, 761 candidates.

## Consequences
- Only 10 edges pass 4 qualified papers + 75% agreement; this is a property of 246 papers over 548 concepts (460 unmapped concepts are singletons), not of the threshold. Wind speed -> PM2.5 (5 papers decrease, 2 increase) and boundary layer height -> PM2.5 (6 vs 5) are candidates, not rules, because direction agreement is below 75%: the literature really does disagree (dust/transport episodes, high-wind-with-fire, condition-specific signs).
- Weights are not calibrated probabilities. UI wording: "evidence from N independent papers".

## How to undo
Change `weight = e.weight_b_grade` or `weight_c_wsum` in `scripts/61_literature_edges.py` and rerun; thresholds are constants at the top of the script. Citations above are from memory, not fetched; verify before external use.
