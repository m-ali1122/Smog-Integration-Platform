#!/usr/bin/env python
"""Write data/VARIABLES.md and data/SOURCES_FROM_PAPERS.md from data/derived/variable_evidence.json (+ dataset_mentions.csv).

Quote choice is curated (PICK = indices into each variable's ranked candidate list, chosen after reading them).
Every quote is re-verified to occur in the paper's page text (NFKC + whitespace-normalised) before writing.
"""
from __future__ import annotations
import json, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pandas as pd
from lib.paths import CORPUS_TEXT, DATA, DATA_DERIVED

# var -> (label, role, CF standard name (table v95) or note, open-meteo/other name, dataset status)
META = {
 "blh": ("Boundary layer height (mixing height)", "driver", "atmosphere_boundary_layer_thickness", "archive: boundary_layer_height (m, ERA5 only)", "weather_hourly.blh_m"),
 "wind_speed": ("Wind speed (10 m)", "driver", "wind_speed", "archive: wind_speed_10m (km/h converted to m/s)", "weather_hourly.wind10m_ms"),
 "wind_direction": ("Wind direction (10 m)", "driver", "wind_from_direction", "archive: wind_direction_10m (deg)", "weather_hourly.winddir10m_deg (daily: vector mean)"),
 "rh": ("Relative humidity (2 m)", "driver", "relative_humidity", "archive: relative_humidity_2m (%)", "weather_hourly.rh2m_pct"),
 "temperature": ("Air temperature (2 m)", "driver", "air_temperature", "archive: temperature_2m (degC)", "weather_hourly.t2m_c"),
 "inversion": ("Temperature inversion strength", "driver", "no CF name (derived: air_temperature difference between levels)", "NOT in Open-Meteo archive (temperature_850hPa/925hPa return all-null for ERA5 archive, probed 2026-11-05)", "GAP: not fetched; candidate source = ERA5 pressure levels via CDS (key) or Open-Meteo historical-forecast API"),
 "precipitation": ("Precipitation (wet scavenging)", "driver", "precipitation_amount", "archive: precipitation (mm per hour)", "weather_hourly.precip_mm"),
 "surface_pressure": ("Surface pressure", "driver", "surface_air_pressure", "archive: surface_pressure (hPa)", "weather_hourly.sp_hpa"),
 "solar_radiation": ("Shortwave solar radiation", "driver", "surface_downwelling_shortwave_flux_in_air", "archive: shortwave_radiation (W/m2)", "weather_hourly.ssrd_wm2"),
 "dew_point": ("Dew point (2 m)", "driver", "dew_point_temperature", "archive: dew_point_2m (degC)", "weather_hourly.dewpoint_c"),
 "cloud_cover": ("Cloud cover", "driver", "cloud_area_fraction", "archive: cloud_cover (%)", "weather_hourly.cloud_pct"),
 "visibility": ("Visibility", "outcome / smog proxy", "visibility_in_air", "NOT in Open-Meteo archive (all-null, probed)", "GAP: not fetched (airport METAR visibility would need another source; planned)"),
 "pm25": ("PM2.5", "outcome", "mass_concentration_of_pm2p5_ambient_aerosol_particles_in_air", "air-quality API: pm2_5 (ug/m3, CAMS); ground truth: AirNow 'Raw Conc.'", "ground_truth_daily.pm25_ugm3; aq_model_daily.pm25_ugm3"),
 "pm10": ("PM10", "outcome", "mass_concentration_of_pm10_ambient_aerosol_particles_in_air", "air-quality API: pm10", "aq_model_daily.pm10_ugm3"),
 "aod": ("Aerosol optical depth", "driver / outcome", "atmosphere_optical_thickness_due_to_ambient_aerosol_particles (CF 'optical thickness', not 'depth')", "air-quality API: aerosol_optical_depth (550 nm)", "aq_model_daily.aod550"),
 "no2": ("Nitrogen dioxide", "driver / outcome", "mass_concentration_of_nitrogen_dioxide_in_air", "air-quality API: nitrogen_dioxide", "aq_model_daily.no2_ugm3"),
 "co": ("Carbon monoxide", "driver / outcome", "mass_concentration_of_carbon_monoxide_in_air", "air-quality API: carbon_monoxide", "aq_model_daily.co_ugm3"),
 "o3": ("Ozone", "driver / outcome", "mass_concentration_of_ozone_in_air", "air-quality API: ozone", "aq_model_daily.o3_ugm3"),
 "so2": ("Sulfur dioxide", "driver / outcome", "mass_concentration_of_sulfur_dioxide_in_air", "air-quality API: sulphur_dioxide", "aq_model_daily.so2_ugm3"),
 "fire": ("Fire activity / crop-residue burning (counts, FRP)", "driver", "fire_radiative_power (counts: no CF name)", "NASA FIRMS VIIRS S-NPP 375 m archive (keyless country CSVs)", "fire_daily.parquet (satellite group)"),
 "dust": ("Mineral dust", "driver", "mass_concentration_of_dust_dry_aerosol_particles_in_air", "air-quality API: dust", "aq_model_daily.dust_ugm3"),
}
PICK = {"blh": [0, 1, 3, 5], "rh": [2, 3, 5, 6], "wind_speed": [0, 1, 3, 5], "wind_direction": [0, 2, 5, 6],
        "temperature": [0, 1, 2, 4], "inversion": [3, 5, 6, 2], "precipitation": [3, 5, 6, 4],
        "surface_pressure": [2, 4, 5, 6], "solar_radiation": [1, 4, 0, 5], "dew_point": [0, 1, 2], "cloud_cover": [1, 5, 3],
        "visibility": [1, 2, 3, 4], "pm25": [], "pm10": [3, 6, 1, 0], "aod": [1, 5, 2, 4], "no2": [0, 3, 5, 6], "co": [0, 1, 2, 3],
        "o3": [0, 2, 4, 6], "so2": [0, 1, 2, 3], "fire": [2, 4, 0, 3], "dust": [0, 2, 3, 6]}


def verified(pid: str, page: int, quote: str) -> bool:
    import importlib.util
    spec = importlib.util.spec_from_file_location("m", Path(__file__).with_name("43_variables_from_papers.py"))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    for line in (CORPUS_TEXT / f"{pid}.jsonl").open():
        pg = json.loads(line)
        if pg["page"] == page and quote in m.norm(pg["text"]):
            return True
    return False


def main() -> None:
    ev = json.loads((DATA_DERIVED / "variable_evidence.json").read_text())
    PICK["pm25"] = [4, 19, 9]  # curated: PM2.5 sentences that name a meteorological driver
    lines = ["# Variables (chosen from the papers)\n",
             "Generated by `scripts/43_variables_from_papers.py` + `43b_write_variables_md.py` on the 1,653 corpus papers with judged `rel >= 2`.",
             "Quotes: NFKC + whitespace-collapsed from `corpus/text/<id>.jsonl`; each was re-checked to occur on the stated page. `n_papers` = papers with a sentence that mentions the variable together with smog/PM/haze context and a causal/associative verb (a screening count, not a claim-level count).",
             "CF names are checked against the CF Standard Name Table **v95** (2026-09-16, https://cfconventions.org/Data/cf-standard-names/95/build/cf-standard-name-table.html; local copy `ontology/cache/cf-standard-name-table.xml`). "
             "Open-Meteo names are checked against https://open-meteo.com/en/docs/historical-weather-api and https://open-meteo.com/en/docs/air-quality-api.\n"]
    n_ok = n_bad = 0
    for k, (label, role, cf, om, store) in META.items():
        e = ev[k]
        lines += [f"## {label}", f"- role: {role}", f"- CF standard name: `{cf}`", f"- source variable: {om}", f"- stored as: {store}",
                  f"- n_papers (screening): {e['n_papers_with_driver_sentence']}", "", "| openalex_id | DOI | page | verbatim quote |", "|---|---|---|---|"]
        rows = 0
        for i in PICK[k]:
            c = e["top"][i]
            if not verified(c["openalex_id"], c["page"], c["quote"]):
                n_bad += 1; print("QUOTE NOT VERIFIED", k, c["openalex_id"]); continue
            n_ok += 1; rows += 1
            q = c["quote"].replace("|", "\\|")
            lines.append(f"| {c['openalex_id']} | {c['doi']} | {c['page']} | \"{q}\" |")
        assert rows >= 3, f"{k}: only {rows} verified papers"
        lines.append("")
    (DATA / "VARIABLES.md").write_text("\n".join(lines))
    print("quotes verified", n_ok, "failed", n_bad)

    d = pd.read_csv(DATA_DERIVED / "dataset_mentions.csv")
    out = ["# Datasets the papers say they used\n",
           "Screening count over the 1,653 corpus papers with `rel >= 2` (regex over full text; `n_papers` = papers mentioning the name at least once, so a literature-review mention counts too; it measures how common a dataset is in this literature, not how many papers used it as primary data).",
           "Generated by `scripts/43_variables_from_papers.py` (data/derived/dataset_mentions.csv).\n",
           "| dataset | n_papers | n_mentions | we fetch it? |", "|---|---|---|---|"]
    fetched = {"ERA5": "yes, via Open-Meteo archive (models=era5)", "CAMS": "yes, via Open-Meteo air-quality API (2022-08 onward)",
               "US Embassy/AirNow": "yes (AirNow State Dept files)", "NASA FIRMS": "yes, VIIRS S-NPP keyless country CSVs",
               "VIIRS": "yes (FIRMS fire detections)", "MODIS": "planned: MODIS fires/AOD need Earthdata login/key", "MERRA-2": "planned (Earthdata login)",
               "OpenAQ": "key_needed", "CPCB (India)": "blocked: no keyless bulk API verified", "TROPOMI/Sentinel-5P": "planned (Copernicus/GEE login)",
               "HYSPLIT": "planned (transport group; NOAA READY needs run, ARL archive is keyless)", "AERONET": "planned (keyless download, per-site)",
               "PurpleAir": "key_needed", "IQAir": "no (commercial terms)", "ERA-Interim": "no (superseded by ERA5)"}
    for r in d.itertuples():
        out.append(f"| {r.dataset} | {r.n_papers} | {r.n_mentions} | {fetched.get(r.dataset, 'no / not yet assessed')} |")
    (DATA / "SOURCES_FROM_PAPERS.md").write_text("\n".join(out) + "\n")


if __name__ == "__main__":
    main()
