# forecast/ contract — probabilistic smog forecasts

> **Status (2026-11-30): planned, not built.** No forecast model or forecast number exists yet. This file is the spec for that work.

Inherits `CENTRAL.md` §1.5.

- Horizons (decision 0003): **H1 = 3–5 days, H2 = 7–10 days, H3 = 10–15 days**.
- Target: the daily PM2.5 class (classes from `data/derived/aq_classes.csv`) and PM2.5 itself. Output is a probability
  per class plus a predictive interval, never a single number alone.
- Every forecast states its inputs (source groups), model version and training period, and it links to the KG
  edges that justify its features.
- Baselines that must be beaten (and reported): climatology (same calendar window, previous years), persistence,
  and CAMS (for H1 only, since CAMS reaches ~5 days).
- Evaluation: rolling-origin backtest by season. Metrics: Brier score / ranked probability score, CRPS, and
  hit/false-alarm rate for "hazardous" days. Never evaluate on training days.
- Model choice is a decision record that cites B09 papers.
