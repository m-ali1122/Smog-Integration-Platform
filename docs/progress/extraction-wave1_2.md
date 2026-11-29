# extraction-wave1_2 progress
STATUS: DONE (2026-11-05)
DONE: all 12 papers in extraction/batches/wave1_2.csv written to extraction/papers/. Checker: 0 failures (whole corpus run: claims 348 ok / 0 fail, datasets 156 ok / 0 fail).
NEXT: none for this batch.
ISSUES:
- Several papers have little causal smog content (W4205603735 emission inventory, W2940249484 policy review, W2962633589 ice core, W4400063957 spider silk, W7167260167 energy-health); these have a "note" and few claims.
- W3115614402 (manuscript PDF) has line numbers interleaved in the text layer; dataset quotes there include line numbers (verbatim) to pass the checker.
- Magnitudes expressed in 1e-9 units (W4220663560 c3) stored as 8.16 with unit "1e-9 kg m-3" because the checker needs the value in the quote.
- Sentences spanning a page break cannot be quoted (dropped a winter-transport claim in W2962633589, a winter-smog definition in W2940249484).
