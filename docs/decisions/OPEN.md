# Open questions / proposals (orchestrator decides)

- [user] Unpaywall needs an email per request. Not used until the user approves. OpenAlex OA locations derive largely from Unpaywall data anyway.
- [user] API keys that would raise coverage: OPENALEX_API_KEY (free), CORE_API_KEY (free), ELSEVIER_API_KEY / SPRINGER_API_KEY (TDM; best on the university network).
- [user] More API keys needed by phase 4: OpenAQ v3 (401 without a key), NASA FIRMS MAP_KEY, NASA Earthdata login, Copernicus Data Space account.
- [orch] Licences: pymupdf is AGPL and tigramite is GPL-3. Fine internally; review before hosting a public viewer. Open-Meteo free tier is non-commercial (CC BY); a commercial pitch may need the paid tier.
- [orch] News section variants (sport/sports, front-page/front, back-page/back): merge to canonical in the relevance stage via a mapping table; keep the raw value.
- [orch] News CreationDate == folder date always (probably scrape date). Check it against the "Published in ..." date in the body before using it as an event date.
- [user] OpenAlex without a key gets about 100 list requests a day (shared budget), so harvest pages 2–3 are blocked. The user should create a free key at openalex.org (signup needs their own email) and export OPENALEX_API_KEY.
- [user] SCImago CSV download is behind a Cloudflare 403. The user should download it in a browser (scimagojr.com → Journal Rankings → Download data) to corpus/raw/scimago/scimagojr_<year>.csv. Until then s_venue uses the OpenAlex citedness percentile fallback (not true SJR quartiles).
- [user] A Semantic Scholar API key (free request form) would lift the heavy 429 throttling on abstract enrichment (~50% of candidates lack abstracts).
- [orch] Selection v1.1 picks 6,268 of 8,202 (floors too weak; noise is in extended, plus B10/B13/B14). The fetch runs best-first anyway. A stage B judge (Haiku batches over title+abstract) prunes before claim extraction. Re-floor after judging.
- [orch] Proposal: add source_group `ground_remote_sensing` to data/CONTRACT.md for ground-based remote sensing (AERONET sun photometers, lidar, MAX-DOAS). They are neither station in-situ (`ground_truth`) nor satellite, so the ablation groups mis-attribute them. Until the data/CONTRACT.md owner decides, extraction rows use kind `other` + source_group `satellite` (6 AERONET rows in 6 papers).


## Extraction impact: supplement_only PDFs (2026-11-05)

The PDF validator accepted Supplementary Information as the paper. Affected ids: W4214672476, W7164199139, W2521686738, W2802655500.
- W2521686738 and W2802655500: `extraction/papers/W2521686738.json` and `W2802655500.json` were built on SI text. The real paper PDFs/text are now in corpus (pdfs/B03, pdfs/B08). **Re-extract both** (quotes/pages will differ).
- W4214672476, W7164199139: no real PDF yet (manifest `failed`); no extraction exists. Re-try with `scripts/20_fetch_pdfs.py --retry-transient`, otherwise they go to the paywalled list.
