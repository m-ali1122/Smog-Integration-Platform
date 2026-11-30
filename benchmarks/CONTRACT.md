# benchmarks/ contract — which source contributes how much

> **Status (2026-11-30): planned, not built.** It depends on `forecast/`. This file is the spec for that work.

Inherits `CENTRAL.md`. This answers the user's experiment question: *if we used only news, or only climate, or
climate + satellite… how well would each do?*

- Ablation matrix over the source groups in `data/CONTRACT.md`: each group alone, cumulative additions, and
  leave-one-out from the full set. Each also runs with and without KG-derived features (literature edges as
  priors).
- The same target, horizons, backtest splits and metrics as `forecast/CONTRACT.md`, so the numbers are comparable.
- Output: `benchmarks/results/<run_id>/metrics.parquet` (`config, group_set, horizon, metric, value, ci_low,
  ci_high, n_days`), and `benchmarks/REPORT.md` with plain-language findings and confidence intervals
  (block bootstrap over days). Differences inside the CI are reported as "no clear difference".
- Each run's config is saved, and every number in REPORT.md cites its run_id.
