# Extraction worker brief (scale-up after the 20-paper pilot)

Read first: `CENTRAL.md`, `extraction/CONTRACT.md` (schema v2), `extraction/pilot/PILOT_REPORT.md` (the
"Recommendation for scaling" section), `ontology/term_map.csv` (local_label list), and one pilot builder
(`extraction/pilot/builders/mk.py` + `p01.py`) as the pattern to copy.

## Your batch
`extraction/batches/<batch>.csv`. Prepare input with `scripts/30_extract_prep.py`. Put builder scripts in
`extraction/builders/<batch>/` (copy `mk.py`; don't edit the pilot's copy). Write
`extraction/papers/<openalex_id>.json` **as soon as each paper is finished**. You may be cut off at any time.
Skip a paper whose JSON already exists.

## Rules (binding)
- Only what the text states. A quote is 1–3 contiguous sentences from ONE page, with no ellipsis. Copy numbers, units
  and minus signs exactly. Numbers in `magnitude` must be in the quote.
- Margin line numbers (a line that is only an integer between text lines, e.g. "286"): leave them out of your quote; the checker ignores such
  lines in the page and the quote. Never drop numbers that sit inside a text line.
- Magnitude (schema v2.2) = effect size only: a change (absolute or %), coefficient, correlation, elasticity or contribution share.
  Before/after LEVELS are not a magnitude. If the paper itself states the change, use it. Otherwise `magnitude: null` and
  `"levels": {"before": x, "after": y, "unit": u}` with both numbers copied from the quote. A single peak/mean/threshold value: magnitude null.
- Set `is_own_finding=false` when the sentence carries a citation, an "et al." or a reference number, or reports earlier work.
- `lag` only if stated. Skip health-outcome claims (PM → disease). Skip numbers that are only in supplements, tables or figures.
- Add one `datasets` row per distinct data product used, quoting the sentence that names it. A claim gets `dataset_ids` only
  when its analysis clearly used that dataset.
- Direction (schema v2.1): `associated` = a relationship is stated or tested but its sign is not stated ("|r| > 0.6", "highly
  predictive", Granger causality with unstated sign, "affects", "driven by"). `mixed` = ONLY when the paper states the sign
  differs by condition, region or season. If the sign is not in the quote, use `associated`, never `mixed`.
- Off-topic paper (not about smog drivers, e.g. spider silk, ice core): write `claims: []` and `"note": "off_topic: <why>"`,
  so the scoring can learn from it.
- AERONET-type ground-based remote sensing: `kind` "other", `source_group` "satellite" for now (see docs/decisions/OPEN.md).
- Fill `cause_term`/`effect_term` only with an exact `local_label` from `term_map.csv`. Otherwise use null. Never invent terms.
- A paper with no usable causal claims still gets a JSON (claims: [], datasets as found) plus a `"note"`.
- After each paper, run `.venv/bin/python scripts/31_check_claims.py` and fix failures by re-reading the page.
  **Do not edit the checker, the contract, the term map or other batches' files.** Report problems instead.
- Progress: `docs/progress/extraction-<batch>.md` (STATUS/DONE/NEXT/ISSUES), updated after every paper.

## Final report (under 150 words)
Papers done / skipped, claims (own/cited), checker result, notable issues, and new label gaps you saw often.

## Added 2026-11-05
- If a paper's JSON already exists when you reach it, skip it. Do not overwrite it, even if it is in your batch.
- Cause/effect labels name the variable, not the scenario ("anthropogenic emissions", not "20% emission reduction"). Put the scenario
  in `condition`. `direction` is the sign of the relationship (more cause → more effect = increases).
