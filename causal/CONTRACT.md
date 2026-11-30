# causal/ contract — two kinds of causal chain, one weighted graph

Inherits `CENTRAL.md` §7.

## A. Literature (rule-based) edges: `causal/literature_edges.parquet`

> **Status (2026-11-30): built.** `scripts/61_literature_edges.py` writes this file and `kg/out/edges.parquet`; weighting is decision 0005.

Aggregate `extraction/` claims by (cause concept, effect concept, direction, optional condition) after ontology
mapping.

- **Independent support** = distinct papers with `is_own_finding=true`. Reviews and citing claims are listed
  but count as 0. Papers that share ≥ 50% of their authors and the same dataset count once (design choice;
  decision record required).
- **Admission threshold** to become a *rule edge*: ≥ 4 independent supporting papers from venues with
  `s_venue ≥ 16`, with direction agreement ≥ 75% among papers stating a direction. The user specified "4–5 strong
  papers". Below the threshold, the edge exists as a *candidate edge*.
- **Weight components** (stored, not just summed): `n_support, n_contra, mean_venue, mean_impact, design_mix,
  region_match, consistency`. The combining formula is a decision record. Options to compare: a log-count
  Bayesian evidence score, a GRADE-style tiering (GRADE is a credible evidence-grading framework from health
  science), or a simple weighted sum. Pick with evidence.
- Chains = paths of admitted edges (e.g. crop burning → smoke/BC emissions → PM2.5, modulated by
  low BLH + low wind).

## B. Data-discovered edges: `causal/data_edges.parquet`

> **Status (2026-11-30): planned, not built.** No PCMCI+ run exists yet.

- Primary method: **PCMCI+** (Tigramite, Runge et al.), which handles lags and autocorrelated time series and
  conditions on confounders. Robustness checks: a second method (e.g. PCMCI with a nonlinear CI test, or
  convergent cross mapping for nonlinear coupling), bootstrap, and year-by-year stability. Methods are chosen
  from the B10 papers. Cite them.
- Literature edges are fed in as **background knowledge** (Tigramite `link_assumptions`) **only in a
  labelled variant run**. Always also run without them, so the data can disagree with the literature.
- Output per edge: `cause_var, effect_var, lag_days, val (strength), p_value, method, n_obs, place_id,
  period, stability, run_id`. Each run's config is saved in `causal/runs/<run_id>/config.yaml`.
- Wording: *data-supported*, never *proven*.

## C. Combined graph

> **Status (2026-11-30): planned, not built.**

Both edge types live in the KG with `edge_kind = literature|data|both`. Agreement and disagreement between
them is a reported result (`causal/AGREEMENT.md`), not something to smooth over.
