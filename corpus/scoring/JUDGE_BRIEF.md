# Stage-B relevance judge brief (RUBRIC.md s_relevance stage B)

Input: `corpus/scoring/judge_input/batch_NN.jsonl`. Each line has `openalex_id, title, abstract, abstract_source`.
Output: `corpus/scoring/judgements/batch_NN.jsonl`. Write one JSON line per input line, in the same order, and
**append as you go** (at least every 25 papers). If the output file exists, resume after the last id already in it.

The project is a causal knowledge graph of what drives **smog / PM2.5 / PM10 / haze / photochemical smog / poor air
quality episodes**. Drivers include weather (boundary layer, inversion, wind, humidity, temperature, rain, stagnation),
emissions (crop or biomass burning, fires, brick kilns, traffic, industry, heating, fireworks, dust), transport,
chemistry, and large-scale climate. Forecasting and causal-method papers on PM or AQ also count.

For each paper output:
```
{"openalex_id": "...", "rel": 0-3, "method": 0-3, "pairs": ["driver -> outcome", ...], "reason": "<= 15 words"}
```
- `rel`:
  - 3 = quantifies a driver → smog/PM/AQ relationship (correlation, regression, model sensitivity, effect size).
  - 2 = states or tests such a relationship qualitatively, or forecasts PM/AQ from drivers.
  - 1 = on air pollution but gives no driver → outcome relationship (e.g. health effects of PM only, instrument
    papers, exposure assessment, toxicology).
  - 0 = off-topic.
- `method`:
  - 3 = causal-inference / causal-discovery method or multi-year observational time-series analysis.
  - 2 = statistical or ML model, or a chemical-transport model with sensitivity runs.
  - 1 = descriptive or case study.
  - 0 = none or not applicable.
- `pairs`: up to 4 short driver → outcome pairs that the abstract actually states, e.g. "low boundary layer height -> higher PM2.5".
  Leave the list empty if there are none. **Use only what the text says.** Do not add background knowledge.
- Health-outcome papers, where PM is the cause and disease the effect, are `rel` ≤ 1 unless they also analyse PM's drivers.

Be strict and consistent. Do not skip lines. At the end, report counts of rel 0/1/2/3 and any malformed input lines.
