import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lib import datalib as dl
from lib.paths import DATA_DERIVED


def good_hourly(tz="Asia/Karachi", lon=74.35, days=5):
    t = pd.date_range("2024-01-01", periods=24 * days, freq="h", tz="UTC")
    local = t.tz_convert(tz)
    noon = 12 - lon / 15 + local[0].utcoffset().total_seconds() / 3600 - local[0].utcoffset().total_seconds() / 3600
    # radiation peak at local solar noon: UTC hour of noon = 12 - lon/15
    utc_hour = t.hour + t.minute / 60
    ssrd = np.maximum(0, 600 * np.cos((utc_hour - (12 - lon / 15)) / 12 * np.pi))
    return pd.DataFrame({"time_utc": t, "ssrd_wm2": ssrd})


def test_solar_alignment_passes_on_good_and_fires_on_shift():
    good = good_hourly()
    assert dl.check_solar_noon_alignment(good, "Asia/Karachi", 74.35) == []
    shifted = good.copy(); shifted["time_utc"] = shifted["time_utc"] + pd.Timedelta(hours=5)  # local/UTC mix-up
    assert dl.check_solar_noon_alignment(shifted, "Asia/Karachi", 74.35), "timezone shift must be detected"


def test_negative_pm_fires():
    df = pd.DataFrame({"pm25_ugm3": [10.0, -5.0, 30.0]})
    assert dl.check_ranges(df) and "pm25_ugm3" in dl.check_ranges(df)[0]
    assert dl.check_ranges(pd.DataFrame({"pm25_ugm3": [0.0, 10.0, 999.0]})) == []


def test_duplicate_place_date_fires():
    df = pd.DataFrame({"place_id": ["a", "b", "c"], "date": ["2024-01-01"] * 3})
    assert dl.check_unique_keys(df, ["place_id", "date"]) == []
    df.loc[2, "place_id"] = "a"
    df.loc[1, "place_id"] = "a"
    assert dl.check_unique_keys(df, ["place_id", "date"])


@pytest.mark.parametrize("col,bad", [("t2m_c", 285.0), ("sp_hpa", 99.4), ("wind10m_ms", 250.0), ("rh2m_pct", 1.5e3),
                                      ("pm25_ugm3", 0.05 * 1e6), ("blh_m", -10.0)])
def test_unit_mismatch_fires(col, bad):
    # Kelvin as degC, kPa as hPa (too low), km/h*something, fraction/percent mixups, mg/m3 vs ug/m3, negative height
    assert dl.check_ranges(pd.DataFrame({col: [bad]}))


def test_required_columns_and_nulls():
    assert dl.check_required(pd.DataFrame({"place_id": ["a"]}), ["place_id", "source_id"])
    df = pd.DataFrame({"place_id": [None], "source_id": ["x"], "source_group": ["weather"]})
    assert dl.check_required(df, ["place_id"])


def test_epa_2024_class_edges():
    assert dl.pm25_class_epa_2024(9.0) == "Good" and dl.pm25_class_epa_2024(9.1) == "Moderate"
    assert dl.pm25_class_epa_2024(125.4) == "Unhealthy" and dl.pm25_class_epa_2024(125.5) == "Very Unhealthy"
    assert dl.pm25_class_epa_2024(225.5) == "Hazardous"
    assert dl.pm25_class_epa_2024(12.0) != "Good"  # old (pre-2024) table would say Good: must not leak


def test_manifest_roundtrip(tmp_path, monkeypatch):
    monkeypatch.setattr(dl, "DATA_RAW", tmp_path)
    m = dl.Manifest("src", "CC0", "http://x")
    (m.dir / "a.json").write_text("{}")
    assert not m.has("a.json")
    m.add("a.json", "http://u", {"p": 1}, dl.sha256_bytes(b"{}"))
    assert dl.Manifest("src", "CC0", "http://x").has("a.json")


# ---------- on-disk derived outputs (skipped until built)
def _load(name):
    p = DATA_DERIVED / name
    if not p.exists():
        pytest.skip(f"{name} not built")
    return pd.read_parquet(p) if name.endswith(".parquet") else pd.read_csv(p)


@pytest.mark.parametrize("name,keys", [("weather_daily.parquet", ["place_id", "date"]), ("aq_model_daily.parquet", ["place_id", "date"]),
                                       ("ground_truth_daily.parquet", ["place_id", "date"]), ("fire_daily.parquet", ["place_id", "date", "radius_km"])])
def test_derived_files_clean(name, keys):
    df = _load(name)
    assert not dl.check_required(df, ["place_id", "date", "source_id", "source_group", "tz"])
    assert not dl.check_unique_keys(df, keys)
    assert not dl.check_ranges(df)
    assert df.source_group.nunique() == 1


def test_weather_hourly_clean():
    df = _load("weather_hourly.parquet")
    assert not dl.check_unique_keys(df, ["place_id", "time_utc"]) and not dl.check_ranges(df)


def test_ground_truth_flags_present():
    df = _load("ground_truth_daily.parquet")
    for c in ["completeness_pct", "n_qc_invalid", "n_qc_suspect", "n_qc_missing", "meets_75pct"]:
        assert c in df.columns
    assert (df.completeness_pct.between(0, 100)).all()


def test_aq_classes_monotone_and_cited():
    df = _load("aq_classes.csv")
    assert df.citation_url.str.startswith("http").all()
    for (s, a), g in df.groupby(["scheme", "averaging"]):
        g = g.sort_values("lower_ugm3")
        up = g.upper_ugm3.dropna().tolist(); lo = g.lower_ugm3.tolist()
        assert lo == sorted(lo)
        assert g.upper_ugm3.iloc[-1] != g.upper_ugm3.iloc[-1], f"{s} {a}: top class must be open-ended"
    epa = df[df.scheme == "US_EPA_AQI_2024"].sort_values("lower_ugm3")
    assert epa.lower_ugm3.tolist() == [0.0, 9.1, 35.5, 55.5, 125.5, 225.5]


def test_places_table():
    p = dl.load_places()
    assert p.place_id.is_unique and p.place_id.iloc[0] == "PAK/punjab/lahore"
    assert p.lat.between(-90, 90).all() and p.lon.between(-180, 180).all()
    # cross-province name trap: Lahore must be in Pakistan's Punjab (31.5N, 74.3E), not elsewhere
    r = p[p.place_id == "PAK/punjab/lahore"].iloc[0]
    assert abs(r.lat - 31.56) < 0.3 and abs(r.lon - 74.35) < 0.3
