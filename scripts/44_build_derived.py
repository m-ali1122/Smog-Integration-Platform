#!/usr/bin/env python
"""Raw -> data/derived/*.parquet. Daily aggregates are in LOCAL time (place timezone from places.csv, stated in column `tz`).

Outputs: weather_hourly, weather_daily, aq_model_hourly(not saved: daily only), aq_model_daily, ground_truth_daily, fire_daily.
Every row carries source_id + source_group. Validators from lib.datalib run on every output; a violation aborts.
"""
from __future__ import annotations
import glob, json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
import pandas as pd
from lib import datalib as dl
from lib.paths import DATA_RAW

W_MAP = {"temperature_2m": "t2m_c", "relative_humidity_2m": "rh2m_pct", "dew_point_2m": "dewpoint_c", "precipitation": "precip_mm",
         "surface_pressure": "sp_hpa", "wind_speed_10m": "wind10m_ms", "wind_direction_10m": "winddir10m_deg",
         "wind_gusts_10m": "gust10m_ms", "boundary_layer_height": "blh_m", "shortwave_radiation": "ssrd_wm2", "cloud_pct": "cloud_pct",
         "cloud_cover": "cloud_pct"}
A_MAP = {"pm2_5": "pm25_ugm3", "pm10": "pm10_ugm3", "nitrogen_dioxide": "no2_ugm3", "carbon_monoxide": "co_ugm3", "ozone": "o3_ugm3",
         "sulphur_dioxide": "so2_ugm3", "dust": "dust_ugm3", "aerosol_optical_depth": "aod550"}
FIRE_PLACES = ["PAK/punjab/lahore", "PAK/islamabad/islamabad", "PAK/punjab/rawalpindi", "PAK/punjab/faisalabad", "PAK/punjab/gujranwala",
               "PAK/punjab/multan", "PAK/punjab/sialkot", "PAK/khyber-pakhtunkhwa/peshawar", "PAK/sindh/karachi", "IND/delhi/delhi",
               "IND/punjab/amritsar", "IND/punjab/ludhiana"]


def read_openmeteo(src: str, vmap: dict, units_to: dict | None = None) -> pd.DataFrame:
    frames = []
    for f in sorted(glob.glob(str(DATA_RAW / src / "*" / "*.json"))):
        pid = Path(f).parent.name.replace("__", "/")
        j = json.loads(Path(f).read_text())
        h = j["hourly"]; u = j["hourly_units"]
        df = pd.DataFrame({"time_utc": pd.to_datetime(h["time"], unit="s", utc=True)})
        for k, c in vmap.items():
            if k in h:
                v = pd.Series(h[k], dtype="float64")
                if units_to and k in units_to:
                    assert u[k] == units_to[k][0], f"{f}: unit of {k} is {u[k]!r}, expected {units_to[k][0]!r}"
                    v = v * units_to[k][1]
                df[c] = v
        df.insert(0, "place_id", pid)
        frames.append(df)
    out = pd.concat(frames, ignore_index=True)
    return out.drop_duplicates(["place_id", "time_utc"], keep="last").sort_values(["place_id", "time_utc"]).reset_index(drop=True)


def add_local(df: pd.DataFrame, places: pd.DataFrame) -> pd.DataFrame:
    tz = places.set_index("place_id")["timezone"]
    df = df.copy(); df["tz"] = df["place_id"].map(tz)
    parts = []
    for z, g in df.groupby("tz"):
        g = g.copy(); g["date"] = g["time_utc"].dt.tz_convert(z).dt.tz_localize(None).dt.normalize(); parts.append(g)
    return pd.concat(parts).sort_index()


def build_weather(places):
    kmh = {"wind_speed_10m": ("km/h", 1 / 3.6), "wind_gusts_10m": ("km/h", 1 / 3.6)}
    h = read_openmeteo("openmeteo_archive", W_MAP, kmh)
    h["source_id"], h["source_group"] = "openmeteo_era5", "weather"
    assert not dl.check_required(h, ["place_id", "time_utc", "source_id", "source_group"]) and not dl.check_unique_keys(h, ["place_id", "time_utc"])
    v = dl.check_ranges(h); assert not v, v
    for pid, g in h.groupby("place_id"):
        r = places[places.place_id == pid].iloc[0]
        bad = dl.check_solar_noon_alignment(g.dropna(subset=["ssrd_wm2"]), r.timezone, r.lon); assert not bad, bad
    dl.write_parquet(h, "weather_hourly.parquet")
    hl = add_local(h, places)
    u = -hl.wind10m_ms * np.sin(np.deg2rad(hl.winddir10m_deg)); vv = -hl.wind10m_ms * np.cos(np.deg2rad(hl.winddir10m_deg))
    hl = hl.assign(_u=u, _v=vv)
    g = hl.groupby(["place_id", "date"])
    d = g.agg(tz=("tz", "first"), n_hours=("t2m_c", "count"), t2m_mean_c=("t2m_c", "mean"), t2m_min_c=("t2m_c", "min"), t2m_max_c=("t2m_c", "max"),
              rh2m_mean_pct=("rh2m_pct", "mean"), dewpoint_mean_c=("dewpoint_c", "mean"), precip_sum_mm=("precip_mm", "sum"),
              sp_mean_hpa=("sp_hpa", "mean"), wind10m_mean_ms=("wind10m_ms", "mean"), gust10m_max_ms=("gust10m_ms", "max"),
              blh_mean_m=("blh_m", "mean"), blh_max_m=("blh_m", "max"), blh_min_m=("blh_m", "min"), ssrd_mean_wm2=("ssrd_wm2", "mean"),
              cloud_mean_pct=("cloud_pct", "mean"), _u=("_u", "mean"), _v=("_v", "mean")).reset_index()
    d["winddir10m_vecmean_deg"] = (np.rad2deg(np.arctan2(-d._u, -d._v)) % 360).round(1)
    d = d.drop(columns=["_u", "_v"])
    d["source_id"], d["source_group"] = "openmeteo_era5", "weather"
    assert not dl.check_unique_keys(d, ["place_id", "date"])
    dl.write_parquet(d, "weather_daily.parquet")
    return h, d


def build_aq(places):
    h = read_openmeteo("openmeteo_aq", A_MAP)
    hl = add_local(h, places)
    g = hl.groupby(["place_id", "date"])
    d = g.agg(tz=("tz", "first"), n_hours=("pm25_ugm3", "count"), **{c: (c, "mean") for c in A_MAP.values()}).reset_index()
    d["pm25_max_ugm3"] = g["pm25_ugm3"].max().values
    d["source_id"], d["source_group"] = "openmeteo_cams_global", "aq_model"
    d = d[d.n_hours > 0]
    assert not dl.check_unique_keys(d, ["place_id", "date"]); v = dl.check_ranges(d); assert not v, v
    dl.write_parquet(d, "aq_model_daily.parquet")
    return d


def build_ground_truth(places):
    rows = []
    man = json.loads((DATA_RAW / "airnow_state" / "MANIFEST.json").read_text())["files"]
    for rel, m in sorted(man.items()):
        df = pd.read_csv(DATA_RAW / "airnow_state" / rel)
        df["place_id"] = m["place_id"]; df["site"] = df["Site"]; df["file"] = rel
        rows.append(df)
    r = pd.concat(rows, ignore_index=True)
    r["local_time"] = pd.to_datetime(r["Date (LT)"], format="%Y-%m-%d %I:%M %p")
    n0 = len(r)
    r = r.drop_duplicates(["place_id", "local_time"], keep="first")
    n_dup = n0 - len(r)
    r["raw"] = r["Raw Conc."].where(r["Raw Conc."] != -999)
    r["qc"] = r["QC Name"]
    # design choice (logged in DATA_REPORT): an hour counts as usable iff QC Valid, 0 <= conc <= 1000 ug/m3
    r["usable"] = (r.qc == "Valid") & r.raw.between(0, 1000)
    r["date"] = r.local_time.dt.normalize()
    g = r.groupby(["place_id", "date"])
    d = g.agg(site=("site", "first"), n_hours_total=("raw", "size"), n_hours_valid=("usable", "sum"),
              n_qc_invalid=("qc", lambda s: int((s == "Invalid").sum())), n_qc_suspect=("qc", lambda s: int((s == "Suspect").sum())),
              n_qc_missing=("qc", lambda s: int((s == "Missing").sum()))).reset_index()
    ok = r[r.usable].groupby(["place_id", "date"])["raw"].agg(pm25_ugm3="mean", pm25_max_ugm3="max").reset_index()
    d = d.merge(ok, on=["place_id", "date"], how="left")
    d["completeness_pct"] = (100 * d.n_hours_valid / 24).round(1)
    d["meets_75pct"] = d.n_hours_valid >= 18  # EPA convention of 75% completeness for a valid 24-h mean
    d["tz"] = d.place_id.map(places.set_index("place_id")["timezone"])
    d["source_id"], d["source_group"] = "airnow_state_dept", "ground_truth"
    assert not dl.check_unique_keys(d, ["place_id", "date"]); v = dl.check_ranges(d, ["pm25_ugm3", "pm25_max_ugm3"]); assert not v, v
    dl.write_parquet(d, "ground_truth_daily.parquet")
    print(f"ground truth: {n_dup} duplicated site-timestamps dropped; {int((~r.usable).sum())} unusable hours of {len(r)}")
    return d


def build_fire(places):
    frames = []
    for f in sorted(glob.glob(str(DATA_RAW / "firms_viirs_snpp" / "*" / "*.csv"))):
        df = pd.read_csv(f, usecols=["latitude", "longitude", "acq_date", "acq_time", "confidence", "frp", "type", "daynight"])
        frames.append(df)
    fr = pd.concat(frames, ignore_index=True)
    fr = fr[(fr.type == 0) & (fr.confidence != "l")]  # presumed vegetation fire, not low confidence
    ts = pd.to_datetime(fr.acq_date + " " + fr.acq_time.astype(str).str.zfill(4), format="%Y-%m-%d %H%M", utc=True)
    out = []
    for pid in FIRE_PLACES:
        p = places[places.place_id == pid].iloc[0]
        la1, lo1 = np.deg2rad(p.lat), np.deg2rad(p.lon); la2, lo2 = np.deg2rad(fr.latitude.values), np.deg2rad(fr.longitude.values)
        a = np.sin((la2 - la1) / 2) ** 2 + np.cos(la1) * np.cos(la2) * np.sin((lo2 - lo1) / 2) ** 2
        dist = 6371.0 * 2 * np.arcsin(np.sqrt(a))
        for rad in (100, 300):
            m = dist <= rad
            loc = ts[m].dt.tz_convert(p.timezone).dt.tz_localize(None).dt.normalize()
            g = pd.DataFrame({"date": loc.values, "frp": fr.frp[m].values}).groupby("date").agg(fire_count=("frp", "size"), frp_sum_mw=("frp", "sum")).reset_index()
            full = pd.DataFrame({"date": pd.date_range(f"{2015}-01-01", "2025-12-31")})
            g = full.merge(g, on="date", how="left").fillna({"fire_count": 0, "frp_sum_mw": 0.0})
            g.insert(0, "radius_km", rad); g.insert(0, "place_id", pid); out.append(g)
    d = pd.concat(out, ignore_index=True)
    d["fire_count"] = d.fire_count.astype(int)
    d["tz"] = d.place_id.map(places.set_index("place_id")["timezone"])
    d["source_id"], d["source_group"] = "firms_viirs_snpp", "satellite"
    assert not dl.check_unique_keys(d, ["place_id", "date", "radius_km"]) and (d.fire_count >= 0).all()
    dl.write_parquet(d, "fire_daily.parquet")
    return d


def main() -> None:
    places = dl.load_places()
    h, wd = build_weather(places); print("weather_hourly", len(h), "weather_daily", len(wd))
    print("aq_model_daily", len(build_aq(places)))
    print("ground_truth_daily", len(build_ground_truth(places)))
    print("fire_daily", len(build_fire(places)))


if __name__ == "__main__":
    main()
