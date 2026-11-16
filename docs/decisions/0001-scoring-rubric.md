# 0001 — Paper scoring rubric v1
Date: 2026-11-04. Status: accepted (orchestrator). Spec: `corpus/scoring/RUBRIC.md`.

**Context.** The user wants us to find and score papers ourselves (no supplied list), favouring top Springer and Elsevier journals.
**Options.** (a) citations only: biased toward old papers; (b) journal list only: ignores the relevance of each paper; (c) a multi-component rubric with stored components (chosen); (d) LLM-only ranking: not reproducible.
**Evidence.** Venue quality uses external measures (SCImago SJR quartile; OpenAlex field- and year-normalised citation percentile) rather than our opinion.
**Decision.** (c). Weights: relevance 30 / venue 25 / impact 20 / region 10 / method 10 / recency 5. These weights are a design choice, not paper-derived.
**Consequences.** Re-weighting is cheap (rerun 12_score + 13_select). Any change must log the old and new selected counts.
**Undo.** Edit the RUBRIC weights and rerun the scripts.

## Amendment 2026-11-04 (user: no cap)
Old: target about 300-400 total (1a) + 150-250 (1b), relevance floor 12. New: select all papers above floors
(relevance >= 12, s_venue >= 8, not retracted, English, article/review); `tier` = core (old quota set, 350 + 200) or
extended (the rest). Effect on the first harvest (stage A only, OpenAlex-citedness venue fallback, SCImago blocked): 550 core, 6,268 selected (5,718 extended).
Undo: restore the quota/target logic in `13_select.py` and only keep `tier == core`.

**Amendment 2026-11-04 (stage B run).** A Haiku judge rated all 2,305 downloaded papers in 12 batches. All ids were validated against the inputs (0 problems).
Consistency rule: rel ≥ 2 requires ≥ 1 stated driver → outcome pair, otherwise it is capped at 1 (50 capped). This was needed because batches disagreed on forecasting papers that name no driver.
Result: rel 3 = 939, rel 2 = 714, rel 1 = 581, rel 0 = 71. **KG-ready set = rel ≥ 2 = 1,653 papers** (`corpus/scoring/judged.csv`). s_relevance_final = stage A (≤ 15) + rel × 5.
