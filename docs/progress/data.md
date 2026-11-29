STATUS: DONE except weather for 14 places (rate-limit-paced; resumable) (2026-11-05)

DONE:
- data/VARIABLES.md (21 variables, CF names checked vs CF table v95, 81 quotes re-verified on stated page), data/SOURCES_FROM_PAPERS.md
- data/SOURCES.md + sources.csv (18 sources; fetched / planned / blocked with provider-page verification notes)
- data/places.csv (18 places, GeoNames ids, via Open-Meteo geocoding; scripts/40_places.py)
- Fetchers (idempotent, MANIFEST.json per source in data/raw/): 40_fetch_openmeteo.py (weather ERA5 + CAMS AQ), 41_fetch_airnow.py (State Dept PM2.5),
  42_fetch_firms.py (VIIRS S-NPP country CSVs)
- 45_aq_classes.py -> data/derived/aq_classes.csv (EPA 2024 + pre-2024, WHO 2021, NEQS; numbers machine-checked in cached official docs)
- lib/datalib.py validators + tests/test_data.py (known-bad tests: negative PM, duplicate place-date, timezone shift, unit mismatch)

NEXT:
- RESUME: `.venv/bin/python scripts/40_fetch_openmeteo.py --kind weather` (a background run was left going; ~100 chunks/h under our 3000/h cap), then `scripts/44_build_derived.py` and `scripts/47_data_report.py`
- let 40_fetch_openmeteo.py finish weather (self-imposed cap 3000 weighted calls/h, 8000/day); rerun it if it stops at the daily cap
- run 44_build_derived.py, 47_data_report.py; full pytest

ISSUES:
- Open-Meteo archive has no visibility / 850 hPa temperature (inversion) -> gaps recorded in VARIABLES.md
- CAMS via Open-Meteo starts 2022-08 (no 2015-2022 model baseline without ADS key)
- Lahore State Dept series ends 2025-02-18 in the public bucket
- AirNow licence: no explicit text found (logged in SOURCES.md)
