# data/ contract — ground truth, weather, satellite, fires, calendars

Inherits `CENTRAL.md`. Layout: `data/raw/<source>/` (untouched downloads + `MANIFEST.json`: url, params,
fetched_at, sha256, licence) → `data/cache/` → `data/derived/*.parquet`.

**Variables are chosen from the papers** (buckets B01–B11), not assumed. A variable enters `derived/` only with a
`data/VARIABLES.md` row listing ≥ 1 paper (DOI) that uses it as a smog driver or outcome, plus its CF standard
name where one exists.

## Source groups (these are also the benchmark ablation groups)

| Group | Candidates (to verify) |
|---|---|
| `ground_truth` | OpenAQ (US consulate Lahore/Karachi/Islamabad, Punjab EPA, PurpleAir via OpenAQ), Pak-EPA bulletins |
| `weather` | Open-Meteo historical + forecast + ensemble (BLH, wind, RH, T, rain, pressure); ERA5 via Open-Meteo |
| `aq_model` | CAMS global AQ forecast/reanalysis via Open-Meteo air-quality API (baseline to beat) |
| `satellite` | NASA FIRMS active fires (VIIRS/MODIS), MODIS/VIIRS AOD, Sentinel-5P TROPOMI NO2/CO, MERRA-2 aerosols |
| `transport` | HYSPLIT back-trajectories (NOAA), if B06 papers justify it |
| `calendar` | crop harvest calendars (FAO / national), festivals (Diwali, Shab-e-Barat fireworks), holidays, school-closure orders |
| `news` | from `news/` (event counts and weights per place-day) |

## Keys

- `place_id` = ISO3 / admin1 slug / city slug (CHIP_pitch convention, e.g. `PAK/punjab/lahore`). Daily
  `date` in local time is stated per table.
- Smog intensity classes come from **standards** (US EPA AQI PM2.5 breakpoints, WHO AQG 2021 interim targets,
  Pakistan NEQS), stored in `data/derived/aq_classes.csv` with citations.
