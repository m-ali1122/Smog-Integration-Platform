#!/usr/bin/env python
"""Write data/sources.csv and data/SOURCES.md (registry). Statuses/claims were verified on provider pages on 2026-11-05; `verified` says how."""
from __future__ import annotations
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pandas as pd
from lib.paths import DATA

COLS = ["source_id", "name", "provider", "source_group", "access", "licence", "licence_url", "temporal_coverage", "spatial_res", "status", "docs_url", "verified", "notes"]
R = [
 ["openmeteo_era5", "Open-Meteo Historical Weather API, ERA5 (models=era5)", "Open-Meteo / ECMWF Copernicus C3S", "weather", "keyless",
  "API data CC BY 4.0; free API non-commercial only; ERA5 itself CC-BY (Copernicus)", "https://open-meteo.com/en/licence",
  "ERA5 1940-present, ~5 day delay; we fetch 2015-01-01 to today-6d, hourly", "0.25 deg (~25 km)", "fetched",
  "https://open-meteo.com/en/docs/historical-weather-api", "docs page read 2026-11-05; limits from https://open-meteo.com/en/pricing (600/min, 5,000/h, 10,000/day, 300,000/month); live probes of variable availability",
  "boundary_layer_height only with models=era5 (era5_land returns all-null); visibility, temperature_850hPa/925hPa and cape return all-null in the archive API (probed). Our self-imposed cap: 300/min, 3000/h, 8000/day weighted calls."],
 ["openmeteo_cams_global", "Open-Meteo Air Quality API, CAMS global (domains=cams_global)", "Open-Meteo / ECMWF CAMS", "aq_model", "keyless",
  "CC BY 4.0 (Open-Meteo); attribution to CAMS required; non-commercial free tier", "https://open-meteo.com/en/licence",
  "Docs: from August 2022 (5-day forecast, every 12 h). Measured for our places: see DATA_REPORT.md (first non-null hour for PAK: 2022-08-04)", "0.4 deg (~45 km), native 3-hourly, served hourly",
  "fetched", "https://open-meteo.com/en/docs/air-quality-api", "docs read 2026-11-05; probes: cams_global returns all-null before 2022-08 for Lahore (years 2013-2022-06 tested)",
  "Before 2022-08 there is NO model air-quality history in this API for South Asia, so CAMS cannot be a baseline for 2015-2022 forecasts here. CAMS reanalysis (EAC4, 2003-) via ADS needs a key (see cams_eac4)."],
 ["openmeteo_cams_europe", "Open-Meteo Air Quality API, CAMS Europe", "Open-Meteo / ECMWF CAMS", "aq_model", "keyless", "CC BY 4.0", "https://open-meteo.com/en/licence",
  "2023-10 (forecast), reanalysis 2013", "0.1 deg", "blocked: Europe domain only", "https://open-meteo.com/en/docs/air-quality-api",
  "probe: domains=cams_europe for Lahore returns HTTP 400 'No data is available for this location'", "Useful only for a European benchmark city (none in our list)."],
 ["cams_eac4", "CAMS global reanalysis (EAC4) via Atmosphere Data Store", "ECMWF / Copernicus ADS", "aq_model", "key_needed",
  "Copernicus licence (CC-BY)", "https://ads.atmosphere.copernicus.eu/", "2003-present, 3-hourly", "0.75 deg", "planned", "https://ads.atmosphere.copernicus.eu/datasets/cams-global-reanalysis-eac4",
  "not re-verified this session (needs ADS account + API key)", "Would give 2015-2022 model PM2.5 history; this is the highest-value key for the aq_model group."],
 ["airnow_state_dept", "US Department of State air quality monitors (embassies/consulates), hourly PM2.5 history", "US Dept of State via EPA AirNow-Tech", "ground_truth", "keyless",
  "US federal government data; NO explicit licence text found on AirNow pages. AirNow states data are not fully validated and are for AQI reporting, not regulatory use", "https://www.airnow.gov/about-the-data/",
  "Lahore 2019-05 to 2025-02-18; Islamabad 2019-2026; Karachi 2019-2025; Peshawar 2019-2025; New Delhi 2015-2026; Kolkata 2015-2025; Dhaka 2016-2025; Kathmandu (Phora Durbar) 2017-2025; Beijing 2008-2025 (see DATA_REPORT.md for exact)",
  "1 point monitor per city (embassy/consulate)", "fetched", "https://www.airnow.gov/international/us-embassies-and-consulates/",
  "public S3 listing https://s3-us-west-1.amazonaws.com/files.airnowtech.org/?prefix=airnow/EmbassyHistorical/ read 2026-11-05; airnow.gov/about-the-data read (disclaimer, no usage terms)",
  "Files: Site,Parameter,Date (LT),...,NowCast Conc.,AQI,Raw Conc.,Conc. Unit,Duration,QC Name. -999 = missing. AQI columns use the pre-2024 EPA table for old data: we use concentrations only. Lahore series stops 2025-02-18 (last file in bucket). Licence is a gap we log: treat as public US government data, cite State Dept/AirNow, do not claim validation."],
 ["openaq", "OpenAQ API v3", "OpenAQ", "ground_truth", "key_needed", "per-source (mostly CC BY 4.0)", "https://docs.openaq.org/about/about", "varies by station",
  "stations", "blocked: key_needed", "https://docs.openaq.org/using-the-api/api-key", "docs say requests are authenticated with X-API-Key; live call without key returned 'Unauthorized. A valid API key must be provided' 2026-11-05",
  "Would add Punjab EPA / PurpleAir / CPCB-fed stations for Lahore and other cities (spatial density)."],
 ["firms_viirs_snpp", "NASA FIRMS VIIRS S-NPP 375 m active fires, yearly country archive CSV", "NASA LANCE FIRMS", "satellite", "keyless",
  "NASA open data policy (full and open sharing); cite FIRMS", "https://www.earthdata.nasa.gov/engage/open-data-services-software-policies/data-information-policy",
  "2015-2025 fetched (2015 and 2025 files exist; 2026 not yet published: HTTP 404)", "375 m pixels; ~1-2 overpasses/day", "fetched", "https://firms.modaps.eosdis.nasa.gov/download/",
  "static files https://firms.modaps.eosdis.nasa.gov/data/country/viirs-snpp/<year>/viirs-snpp_<year>_<Country>.csv return HTTP 200 without key (checked 2026-11-05); /download page itself says the on-demand archive tool needs Earthdata login or email code; policy page read",
  "India files are 40-50 MB/yr: stored filtered to lat 25-34, lon 71-81 (sha256 is of the full stream). Standard-quality archive; NRT replaced after a few months."],
 ["firms_api", "NASA FIRMS Area API (MODIS/VIIRS NRT + archive)", "NASA LANCE FIRMS", "satellite", "key_needed", "NASA open data policy", "https://www.earthdata.nasa.gov/engage/open-data-services-software-policies/data-information-policy",
  "NRT + archive", "375 m / 1 km", "blocked: key_needed", "https://firms.modaps.eosdis.nasa.gov/api/area/", "page read 2026-11-05: 'MAP_KEY is needed'; key is free, 5,000 transactions / 10 min",
  "A MAP_KEY adds NRT (last days) fires needed for live forecasting, MODIS and NOAA-20/21 VIIRS."],
 ["firms_modis_country", "NASA FIRMS MODIS yearly country CSV", "NASA LANCE FIRMS", "satellite", "keyless", "NASA open data policy", "https://www.earthdata.nasa.gov/engage/open-data-services-software-policies/data-information-policy",
  "2000-present", "1 km", "planned", "https://firms.modaps.eosdis.nasa.gov/download/", "HEAD request to /data/country/modis/2023/modis_2023_Pakistan.csv returned 200 (2026-11-05); not downloaded", "Not needed while VIIRS (375 m) covers 2015-2025."],
 ["nasa_power", "NASA POWER daily point API (MERRA-2 / CERES)", "NASA LaRC POWER", "weather", "keyless", "NASA open data policy (cite POWER)", "https://power.larc.nasa.gov/docs/",
  "1981-present (daily)", "0.5 x 0.625 deg", "planned", "https://power.larc.nasa.gov/docs/services/api/", "live call without key returned data 2026-11-05 (T2M, PS, PBLTOP). Docs pages read did not state key/coverage/licence text, so licence wording is unverified",
  "NOT fetched: only candidate extra variable is PBLTOP = pressure at PBL top (kPa), not a height; ERA5 gives boundary_layer_height directly. Adds no variable ERA5 lacks."],
 ["era5_pressure_levels", "ERA5 pressure-level temperature (inversion strength proxy)", "ECMWF CDS", "weather", "key_needed", "CC-BY", "https://cds.climate.copernicus.eu/datasets/reanalysis-era5-single-levels",
  "1940-present", "0.25 deg", "blocked: key_needed", "https://cds.climate.copernicus.eu/datasets/reanalysis-era5-pressure-levels", "licence/coverage read on the single-levels page (CC-BY, 1940-present); pressure-levels page not read",
  "Open-Meteo archive returns all-null for temperature_850hPa, so temperature inversion (76 papers) has no keyless source yet."],
 ["merra2", "MERRA-2 aerosol / meteorology", "NASA GMAO via GES DISC", "satellite", "registration", "NASA open data policy", "https://disc.gsfc.nasa.gov/", "1980-present", "0.5 x 0.625 deg",
  "planned", "https://disc.gsfc.nasa.gov/", "not verified this session (Earthdata login expected)", "Used in 167 corpus papers."],
 ["tropomi_s5p", "Sentinel-5P TROPOMI NO2/CO", "ESA / Copernicus Data Space", "satellite", "registration", "Copernicus open", "https://dataspace.copernicus.eu/", "2018-present", "5.5 x 3.5 km",
  "planned", "https://dataspace.copernicus.eu/", "not verified this session", "Used in 130 corpus papers."],
 ["hysplit_arl", "HYSPLIT back-trajectories (NOAA ARL)", "NOAA ARL", "transport", "keyless", "US government data (NOAA)", "https://www.ready.noaa.gov/", "per meteorological archive",
  "met-data dependent", "planned", "https://www.ready.noaa.gov/HYSPLIT.php", "not verified this session", "367 corpus papers mention HYSPLIT; decide after B06 evidence is read."],
 ["calendar_festivals_holidays", "Festival/holiday/crop-calendar features (Diwali, Shab-e-Barat, Eid, school closures, wheat-rice residue burning windows)", "to be chosen (e.g. national gazettes, FAO crop calendar)", "calendar", "keyless",
  "to be verified", "", "any", "place", "planned", "", "not started", "Dates must be cited per event; design-choice records needed."],
 ["news_counts", "News event counts per place-day", "from news/ pipeline", "news", "keyless", "per outlet", "", "per ingest", "place", "planned", "", "owned by news/ worker", "joined later by place_id + date."],
 ["cpcb_india", "India CPCB national air quality (CAAQMS)", "Central Pollution Control Board", "ground_truth", "registration", "NDSAP (not verified)", "https://airquality.cpcb.gov.in/", "2015-", "stations",
  "planned", "https://airquality.cpcb.gov.in/ccr/", "not verified this session", "94 corpus papers mention CPCB; bulk download access not assessed. Possibly obtainable via OpenAQ (key)."],
 ["geonames_via_openmeteo", "Open-Meteo geocoding API (GeoNames)", "Open-Meteo / GeoNames", "weather", "keyless", "GeoNames CC BY 4.0", "https://www.geonames.org/", "n/a", "point", "fetched",
  "https://open-meteo.com/en/docs/geocoding-api", "used to build places.csv; GeoNames ids kept", "Place metadata, not a model input."],
]


def main() -> None:
    df = pd.DataFrame(R, columns=COLS)
    assert df.source_id.is_unique and set(df.access) <= {"keyless", "key_needed", "registration"}
    assert df.source_group.isin(["ground_truth", "weather", "aq_model", "satellite", "transport", "calendar", "news"]).all()
    df.to_csv(DATA / "sources.csv", index=False)
    md = ["# Data source registry\n", "Machine-readable twin: `data/sources.csv`. `source_group` values are the benchmark ablation groups (`data/CONTRACT.md`). "
          "Status values: fetched | planned | blocked:<why>. `verified` states how each claim was checked (2026-11-05).\n"]
    for g, sub in df.groupby("source_group", sort=False):
        md.append(f"## {g}\n")
        for r in sub.itertuples():
            md += [f"### {r.source_id} - {r.name}", f"- provider: {r.provider}; access: **{r.access}**; status: **{r.status}**",
                   f"- licence: {r.licence} ({r.licence_url})", f"- coverage: {r.temporal_coverage}; resolution: {r.spatial_res}",
                   f"- docs: {r.docs_url}", f"- verified: {r.verified}", f"- notes: {r.notes}", ""]
    (DATA / "SOURCES.md").write_text("\n".join(md))
    print(len(df), "sources;", df.status.str.split(":").str[0].value_counts().to_dict())


if __name__ == "__main__":
    main()
