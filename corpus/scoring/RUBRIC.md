# Paper scoring rubric v1 (decision 0001). Total 0–100

The weights are a **design choice** (no paper prescribes them). They are recorded in `docs/decisions/0001-scoring-rubric.md`.
Every component is stored separately in `scored.csv`, so the weights can be changed and re-run.

| Component | Max | How it is computed (deterministic unless stated) |
|---|---|---|
| `s_relevance` | 30 | Stage A (≤ 15): title/abstract must hit a **driver** term (weather, emission, transport…) **and** an **outcome** term (PM2.5, PM10, smog, haze, AQI, aerosol, O3 smog…). Score by bucket hits, with a title hit counting double. Stage B (≤ 15): a subagent judge reads title + abstract and gives 0–3 for "does it state or test a relationship between a driver and smog/PM, usable as a cause→effect claim?" (3 = quantified relationship, 2 = qualitative relationship, 1 = only background, 0 = off-topic) ×5. Before stage B runs, stage A is scaled ×2. |
| `s_venue` | 25 | SJR quartile of the venue in its best-matching category: Q1 = 25, Q2 = 16, Q3 = 8, Q4/none = 3. If SCImago is missing, OpenAlex 2yr_mean_citedness percentile among candidate venues × 25. |
| `s_impact` | 20 | OpenAlex `citation_normalized_percentile.value` (normalised by field and year) × 20. If missing, use the FWCI percentile within the candidates. |
| `s_region` | 10 | Pakistan/Lahore = 10; IGP or South Asia (India, Bangladesh, Nepal) = 8; other high-smog regions (China, SE Asia, Middle East, Mexico City…) = 6; global or mechanism-only = 5; other single region = 4. |
| `s_method` | 10 | Quantitative evidence of the relationship: observational time series, regression, causal method, model sensitivity runs (+4); multi-year data (+2); a data or code availability statement or a dataset link (+2); defines thresholds or episodes (+2). Abstract keywords in stage A; refined by the judge in stage B. |
| `s_recency` | 5 | 2020+ = 5, 2015–19 = 4, 2010–14 = 3, 2005–09 = 2, older = 1. Old highly cited papers still win on impact. |

**Selection (`13_select.py`), v1.1 (user removed the cap, 2026-11-04):** `selected` = every candidate that passes all
floors: not retracted, English, type article/review, `s_relevance` >= 12, `s_venue` >= 8 (Q3 or better; with the
OpenAlex fallback, citedness percentile >= 0.32). Column `tier`: `core` = the per-bucket-quota top set (phase 1a:
25 per bucket by membership, scarcest bucket first, filled by overall rank to 350; phase 1b: 12 per bucket, filled to
200); `extended` = every other passing paper. `selected.csv` is sorted by `total` descending so downloads go best-first.
Every non-selected paper has a `reason`.
