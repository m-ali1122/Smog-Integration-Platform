# Data source registry

Machine-readable twin: `data/sources.csv`. `source_group` values are the benchmark ablation groups (`data/CONTRACT.md`). Status values: fetched | planned | blocked:<why>. `verified` states how each claim was checked (2026-11-05).

## weather

### openmeteo_era5 - Open-Meteo Historical Weather API, ERA5 (models=era5)
- provider: Open-Meteo / ECMWF Copernicus C3S; access: **keyless**; status: **fetched**
- licence: API data CC BY 4.0; free API non-commercial only; ERA5 itself CC-BY (Copernicus) (https://open-meteo.com/en/licence)
- coverage: ERA5 1940-present, ~5 day delay; we fetch 2015-01-01 to today-6d, hourly; resolution: 0.25 deg (~25 km)
- docs: https://open-meteo.com/en/docs/historical-weather-api
- verified: docs page read 2026-11-05; limits from https://open-meteo.com/en/pricing (600/min, 5,000/h, 10,000/day, 300,000/month); live probes of variable availability
- notes: boundary_layer_height only with models=era5 (era5_land returns all-null); visibility, temperature_850hPa/925hPa and cape return all-null in the archive API (probed). Our self-imposed cap: 300/min, 3000/h, 8000/day weighted calls.

### nasa_power - NASA POWER daily point API (MERRA-2 / CERES)
- provider: NASA LaRC POWER; access: **keyless**; status: **planned**
- licence: NASA open data policy (cite POWER) (https://power.larc.nasa.gov/docs/)
- coverage: 1981-present (daily); resolution: 0.5 x 0.625 deg
- docs: https://power.larc.nasa.gov/docs/services/api/
- verified: live call without key returned data 2026-11-05 (T2M, PS, PBLTOP). Docs pages read did not state key/coverage/licence text, so licence wording is unverified
- notes: NOT fetched: only candidate extra variable is PBLTOP = pressure at PBL top (kPa), not a height; ERA5 gives boundary_layer_height directly. Adds no variable ERA5 lacks.

### era5_pressure_levels - ERA5 pressure-level temperature (inversion strength proxy)
- provider: ECMWF CDS; access: **key_needed**; status: **blocked: key_needed**
- licence: CC-BY (https://cds.climate.copernicus.eu/datasets/reanalysis-era5-single-levels)
- coverage: 1940-present; resolution: 0.25 deg
- docs: https://cds.climate.copernicus.eu/datasets/reanalysis-era5-pressure-levels
- verified: licence/coverage read on the single-levels page (CC-BY, 1940-present); pressure-levels page not read
- notes: Open-Meteo archive returns all-null for temperature_850hPa, so temperature inversion (76 papers) has no keyless source yet.

### geonames_via_openmeteo - Open-Meteo geocoding API (GeoNames)
- provider: Open-Meteo / GeoNames; access: **keyless**; status: **fetched**
- licence: GeoNames CC BY 4.0 (https://www.geonames.org/)
- coverage: n/a; resolution: point
- docs: https://open-meteo.com/en/docs/geocoding-api
- verified: used to build places.csv; GeoNames ids kept
- notes: Place metadata, not a model input.

## aq_model

### openmeteo_cams_global - Open-Meteo Air Quality API, CAMS global (domains=cams_global)
- provider: Open-Meteo / ECMWF CAMS; access: **keyless**; status: **fetched**
- licence: CC BY 4.0 (Open-Meteo); attribution to CAMS required; non-commercial free tier (https://open-meteo.com/en/licence)
- coverage: Docs: from August 2022 (5-day forecast, every 12 h). Measured for our places: see DATA_REPORT.md (first non-null hour for PAK: 2022-08-04); resolution: 0.4 deg (~45 km), native 3-hourly, served hourly
- docs: https://open-meteo.com/en/docs/air-quality-api
- verified: docs read 2026-11-05; probes: cams_global returns all-null before 2022-08 for Lahore (years 2013-2022-06 tested)
- notes: Before 2022-08 there is NO model air-quality history in this API for South Asia, so CAMS cannot be a baseline for 2015-2022 forecasts here. CAMS reanalysis (EAC4, 2003-) via ADS needs a key (see cams_eac4).

### openmeteo_cams_europe - Open-Meteo Air Quality API, CAMS Europe
- provider: Open-Meteo / ECMWF CAMS; access: **keyless**; status: **blocked: Europe domain only**
- licence: CC BY 4.0 (https://open-meteo.com/en/licence)
- coverage: 2023-10 (forecast), reanalysis 2013; resolution: 0.1 deg
- docs: https://open-meteo.com/en/docs/air-quality-api
- verified: probe: domains=cams_europe for Lahore returns HTTP 400 'No data is available for this location'
- notes: Useful only for a European benchmark city (none in our list).

### cams_eac4 - CAMS global reanalysis (EAC4) via Atmosphere Data Store
- provider: ECMWF / Copernicus ADS; access: **key_needed**; status: **planned**
- licence: Copernicus licence (CC-BY) (https://ads.atmosphere.copernicus.eu/)
- coverage: 2003-present, 3-hourly; resolution: 0.75 deg
- docs: https://ads.atmosphere.copernicus.eu/datasets/cams-global-reanalysis-eac4
- verified: not re-verified this session (needs ADS account + API key)
- notes: Would give 2015-2022 model PM2.5 history; this is the highest-value key for the aq_model group.

## ground_truth

### airnow_state_dept - US Department of State air quality monitors (embassies/consulates), hourly PM2.5 history
- provider: US Dept of State via EPA AirNow-Tech; access: **keyless**; status: **fetched**
- licence: US federal government data; NO explicit licence text found on AirNow pages. AirNow states data are not fully validated and are for AQI reporting, not regulatory use (https://www.airnow.gov/about-the-data/)
- coverage: Lahore 2019-05 to 2025-02-18; Islamabad 2019-2026; Karachi 2019-2025; Peshawar 2019-2025; New Delhi 2015-2026; Kolkata 2015-2025; Dhaka 2016-2025; Kathmandu (Phora Durbar) 2017-2025; Beijing 2008-2025 (see DATA_REPORT.md for exact); resolution: 1 point monitor per city (embassy/consulate)
- docs: https://www.airnow.gov/international/us-embassies-and-consulates/
- verified: public S3 listing https://s3-us-west-1.amazonaws.com/files.airnowtech.org/?prefix=airnow/EmbassyHistorical/ read 2026-11-05; airnow.gov/about-the-data read (disclaimer, no usage terms)
- notes: Files: Site,Parameter,Date (LT),...,NowCast Conc.,AQI,Raw Conc.,Conc. Unit,Duration,QC Name. -999 = missing. AQI columns use the pre-2024 EPA table for old data: we use concentrations only. Lahore series stops 2025-02-18 (last file in bucket). Licence is a gap we log: treat as public US government data, cite State Dept/AirNow, do not claim validation.

### openaq - OpenAQ API v3
- provider: OpenAQ; access: **key_needed**; status: **blocked: key_needed**
- licence: per-source (mostly CC BY 4.0) (https://docs.openaq.org/about/about)
- coverage: varies by station; resolution: stations
- docs: https://docs.openaq.org/using-the-api/api-key
- verified: docs say requests are authenticated with X-API-Key; live call without key returned 'Unauthorized. A valid API key must be provided' 2026-11-05
- notes: Would add Punjab EPA / PurpleAir / CPCB-fed stations for Lahore and other cities (spatial density).

### cpcb_india - India CPCB national air quality (CAAQMS)
- provider: Central Pollution Control Board; access: **registration**; status: **planned**
- licence: NDSAP (not verified) (https://airquality.cpcb.gov.in/)
- coverage: 2015-; resolution: stations
- docs: https://airquality.cpcb.gov.in/ccr/
- verified: not verified this session
- notes: 94 corpus papers mention CPCB; bulk download access not assessed. Possibly obtainable via OpenAQ (key).

## satellite

### firms_viirs_snpp - NASA FIRMS VIIRS S-NPP 375 m active fires, yearly country archive CSV
- provider: NASA LANCE FIRMS; access: **keyless**; status: **fetched**
- licence: NASA open data policy (full and open sharing); cite FIRMS (https://www.earthdata.nasa.gov/engage/open-data-services-software-policies/data-information-policy)
- coverage: 2015-2025 fetched (2015 and 2025 files exist; 2026 not yet published: HTTP 404); resolution: 375 m pixels; ~1-2 overpasses/day
- docs: https://firms.modaps.eosdis.nasa.gov/download/
- verified: static files https://firms.modaps.eosdis.nasa.gov/data/country/viirs-snpp/<year>/viirs-snpp_<year>_<Country>.csv return HTTP 200 without key (checked 2026-11-05); /download page itself says the on-demand archive tool needs Earthdata login or email code; policy page read
- notes: India files are 40-50 MB/yr: stored filtered to lat 25-34, lon 71-81 (sha256 is of the full stream). Standard-quality archive; NRT replaced after a few months.

### firms_api - NASA FIRMS Area API (MODIS/VIIRS NRT + archive)
- provider: NASA LANCE FIRMS; access: **key_needed**; status: **blocked: key_needed**
- licence: NASA open data policy (https://www.earthdata.nasa.gov/engage/open-data-services-software-policies/data-information-policy)
- coverage: NRT + archive; resolution: 375 m / 1 km
- docs: https://firms.modaps.eosdis.nasa.gov/api/area/
- verified: page read 2026-11-05: 'MAP_KEY is needed'; key is free, 5,000 transactions / 10 min
- notes: A MAP_KEY adds NRT (last days) fires needed for live forecasting, MODIS and NOAA-20/21 VIIRS.

### firms_modis_country - NASA FIRMS MODIS yearly country CSV
- provider: NASA LANCE FIRMS; access: **keyless**; status: **planned**
- licence: NASA open data policy (https://www.earthdata.nasa.gov/engage/open-data-services-software-policies/data-information-policy)
- coverage: 2000-present; resolution: 1 km
- docs: https://firms.modaps.eosdis.nasa.gov/download/
- verified: HEAD request to /data/country/modis/2023/modis_2023_Pakistan.csv returned 200 (2026-11-05); not downloaded
- notes: Not needed while VIIRS (375 m) covers 2015-2025.

### merra2 - MERRA-2 aerosol / meteorology
- provider: NASA GMAO via GES DISC; access: **registration**; status: **planned**
- licence: NASA open data policy (https://disc.gsfc.nasa.gov/)
- coverage: 1980-present; resolution: 0.5 x 0.625 deg
- docs: https://disc.gsfc.nasa.gov/
- verified: not verified this session (Earthdata login expected)
- notes: Used in 167 corpus papers.

### tropomi_s5p - Sentinel-5P TROPOMI NO2/CO
- provider: ESA / Copernicus Data Space; access: **registration**; status: **planned**
- licence: Copernicus open (https://dataspace.copernicus.eu/)
- coverage: 2018-present; resolution: 5.5 x 3.5 km
- docs: https://dataspace.copernicus.eu/
- verified: not verified this session
- notes: Used in 130 corpus papers.

## transport

### hysplit_arl - HYSPLIT back-trajectories (NOAA ARL)
- provider: NOAA ARL; access: **keyless**; status: **planned**
- licence: US government data (NOAA) (https://www.ready.noaa.gov/)
- coverage: per meteorological archive; resolution: met-data dependent
- docs: https://www.ready.noaa.gov/HYSPLIT.php
- verified: not verified this session
- notes: 367 corpus papers mention HYSPLIT; decide after B06 evidence is read.

## calendar

### calendar_festivals_holidays - Festival/holiday/crop-calendar features (Diwali, Shab-e-Barat, Eid, school closures, wheat-rice residue burning windows)
- provider: to be chosen (e.g. national gazettes, FAO crop calendar); access: **keyless**; status: **planned**
- licence: to be verified ()
- coverage: any; resolution: place
- docs: 
- verified: not started
- notes: Dates must be cited per event; design-choice records needed.

## news

### news_counts - News event counts per place-day
- provider: from news/ pipeline; access: **keyless**; status: **planned**
- licence: per outlet ()
- coverage: per ingest; resolution: place
- docs: 
- verified: owned by news/ worker
- notes: joined later by place_id + date.
