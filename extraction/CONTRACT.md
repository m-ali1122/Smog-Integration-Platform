# extraction/ contract — claims from paper text

Inherits `CENTRAL.md`. Reuses the dengue KG method. Read `~/Desktop/Dengue-only_knowledge-graph/docs/EXTRACTION-CONTRACT.md`
and `PROVENANCE-CONTRACT.md`, and copy what applies into `vendor/dengue_kg/` and this contract.

## Unit of output: a claim

`extraction/papers/<openalex_id>.json`, written per paper (never batched to the end):

```
{ "openalex_id", "doi", "extractor": "<agent/model id>", "extracted_at",
  "datasets": [ {                      # v2 (2026-11-05): per-paper data sources, see "Datasets" below
     "dataset_id": "d<n>", "name": "as written", "provider": "..."|null, "variables": ["as written"],
     "kind": "reanalysis|station|satellite|model_output|emission_inventory|field_campaign|survey|other",
     "source_group": "ground_truth|weather|aq_model|satellite|transport|calendar|news|other",
     "spatial": "text"|null, "temporal": {"from","to","resolution"}|null,
     "url_or_doi": "as stated"|null, "page": <int>, "quote": "<verbatim>" } ],
  "claims": [ {
     "claim_id": "<openalex_id>#c<n>",
     "cause": {"label", "kind": "met_variable|emission_source|event|pollutant|circulation|other"},
     "effect": {"label", "kind": ...},
     "direction": "increases|decreases|no_effect|nonlinear|mixed|associated",   # v2.1: see "Direction values"
     "lag": {"value", "unit", "quote_supports": true|false} | null,
     "magnitude": {"value", "unit", "ci_low", "ci_high", "metric": "r|beta|percent|elasticity|other"} | null,   # v2.2: effect size only
     "levels": {"before": x, "after": y, "unit": u},   # v2.2, optional: only when the quote gives before/after LEVELS, magnitude null
     "condition": "e.g. winter, RH>80%, nighttime" | null,
     "region": {"label", "country_iso3", "lat", "lon"} | null,
     "period": {"from", "to"} | null,
     "study_design": "observational_timeseries|statistical_model|causal_method|ctm_model|field_campaign|satellite|review|other",
     "evidence_eco": "<ECO IRI from ontology/term_map.csv>",
     "page": <int>, "quote": "<verbatim text from corpus/text/...>",
     "is_own_finding": true|false,  # false = the paper is citing someone else
     "dataset_ids": ["d1", ...],    # v2: datasets this claim's analysis used; [] if unclear (never guess)
     "cause_term": "<local_label in ontology/term_map.csv>"|null,   # v2: exact label match only, else null
     "effect_term": "<local_label>"|null
  } ] }
```

## Rules

- **Quote must match the page text verbatim** (after whitespace/hyphenation normalisation). This is checked
  automatically (`tests/test_quotes.py`). Numbers in `magnitude` must appear in the quote (compare magnitudes,
  since minus signs get lost in matching; ranges stay ranges).
- `is_own_finding=false` claims are kept, but in `causal/` they count only as pointers, not as independent
  support.
- Extract only what the text states. No inference across papers here; that happens in `causal/`.
- Progress per batch in `docs/progress/extraction-<batch>.md`.

## Datasets (schema v2, added 2026-11-05)

Why: the KG must later filter claims by data source (benchmark ablation groups in `data/CONTRACT.md`), so each
paper lists the datasets it used and each claim points at them via `dataset_ids`.
- `name`, `variables` as written in the paper; `source_group` is our classification into the `data/CONTRACT.md` groups
  (`other` if none fits, e.g. emission inventories, surveys, lab data); `kind` is the dataset type.
- A dataset needs a verbatim `quote` + `page` like a claim. `dataset_ids` on a claim may be empty; never guess.
- Only datasets the paper itself used (not every dataset it cites in background).

## Direction values (schema v2.1, added 2026-11-05)

Why: v2 used `mixed` as a catch-all for "no sign stated", which mixed two different things (12 claims, 11 of them
sign-unknown). A downstream sign-aware weighting needs to tell "sign unknown" from "sign differs".
- `increases` / `decreases`: the quote states the sign. `no_effect`: tested and null. `nonlinear`: non-monotonic shape.
- `associated` (new): a relationship is stated or tested but its sign is NOT stated, e.g. "|r| > 0.6", "highly
  predictive", Granger causality with unstated sign, "affects", "driven by", "plays a role in".
- `mixed` (redefined): the paper itself states that the sign differs by condition, region or season
  (e.g. positive over one area, negative over another).

## Magnitude rule (schema v2.2, added 2026-11-05)

Why: v2 magnitudes sometimes held a state or level (NO2 "10.549 from 43.167", a viscosity "from 0.2 to 129 Pa s"), which a
weighting step would read as an effect size.
- `magnitude` holds an effect size only: a change (absolute or percent), a coefficient, a correlation, an elasticity or a
  contribution share. Before/after LEVELS and plain state values (a peak, a mean, a threshold) are not a magnitude.
- If the quote states both levels and the paper itself states the change, use the change as the magnitude.
- Otherwise set `magnitude: null` and add `"levels": {"before": x, "after": y, "unit": u}`, both numbers copied from the quote
  (the checker requires both in the quote, sign-aware). A single level with no comparison: magnitude null, no `levels`.

## Checker (scripts/31_check_claims.py, tests/test_quotes.py)

- Quote must be on the stated page (not a window). Normalisation: NFKC, ligatures, whitespace, line-break
  hyphenation (both readings), all dash glyphs unified to `-` but **never removed** (the dengue validator deleted
  them; we do not, so a lost minus fails). A quote starting with a digit cannot match text preceded by a sign minus.
- `magnitude.value/ci_low/ci_high` must occur in the quote with the matching sign (`1-3` is a range, positive).
  A dash/minus + space + digit right after `=`, `(`, `of` or a comparison (`r = – 0.16`) is a negative sign, not a range.
- Manuscript margin line numbers: lines of the page text that are only an integer (optional whitespace, tabs, nbsp) are removed
  from BOTH page and quote before the comparison (`_strip_margin`); numbers inside text lines are never touched. Write quotes
  without the margin numbers. A magnitude that occurs only as a margin line number is not "in the quote".
- `levels` (v2.2), if present, needs `before`, `after`, `unit`; both numbers must occur in the quote.
- Report: `extraction/check_report.md`.
- `lag` only with `quote_supports: true` and the value present in the quote. `evidence_eco` must be an ECO IRI in
  `ontology/term_map.csv`. No `...` elision: quotes are contiguous, <= 600 characters.
