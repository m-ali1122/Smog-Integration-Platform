"""Shared helpers for the data layer (data/CONTRACT.md): manifest writing, polite HTTP, place table."""
from __future__ import annotations

import hashlib
import json
import time
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests

from lib.paths import DATA, DATA_DERIVED, DATA_RAW, USER_AGENT

HEADERS = {"User-Agent": USER_AGENT}  # generic UA; never an email (CENTRAL 3)
PLACES_CSV = DATA / "places.csv"


def utcnow() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def http_get(url: str, params: dict | None = None, *, retries: int = 6, timeout: int = 120,
             stream: bool = False) -> requests.Response:
    """GET with exponential backoff on 429/5xx. Raises on final failure (no silent pass)."""
    delay = 5.0
    last = None
    for _ in range(retries):
        try:
            r = requests.get(url, params=params, headers=HEADERS, timeout=timeout, stream=stream)
        except requests.RequestException as e:  # logged, retried, raised at the end
            last = e
            print(f"  net error {e!r}; sleep {delay}s")
        else:
            if r.status_code in (429, 500, 502, 503, 504):
                last = RuntimeError(f"HTTP {r.status_code} {url}")
                print(f"  HTTP {r.status_code}; sleep {delay}s")
            else:
                return r
        time.sleep(delay)
        delay = min(delay * 2, 300)
    raise RuntimeError(f"giving up on {url}: {last!r}")


class Manifest:
    """data/raw/<source>/MANIFEST.json: one entry per raw file (url, params, fetched_at, sha256, licence)."""

    def __init__(self, source: str, licence: str, licence_url: str):
        self.dir = DATA_RAW / source
        self.dir.mkdir(parents=True, exist_ok=True)
        self.path = self.dir / "MANIFEST.json"
        self.licence, self.licence_url = licence, licence_url
        self.doc = json.loads(self.path.read_text()) if self.path.exists() else {
            "source": source, "licence": licence, "licence_url": licence_url, "files": {}}

    def has(self, rel: str) -> bool:
        return rel in self.doc["files"] and (self.dir / rel).exists()

    def add(self, rel: str, url: str, params: dict | None, sha256: str, **extra) -> None:
        self.doc["files"][rel] = {"url": url, "params": params or {}, "fetched_at": utcnow(),
                                  "sha256": sha256, **extra}
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.doc, indent=1, sort_keys=True))
        tmp.replace(self.path)


def load_places() -> pd.DataFrame:
    return pd.read_csv(PLACES_CSV)


def write_parquet(df: pd.DataFrame, name: str) -> Path:
    DATA_DERIVED.mkdir(parents=True, exist_ok=True)
    p = DATA_DERIVED / name
    df.to_parquet(p, index=False)
    return p


# ---------------------------------------------------------------- validators (each has a known-bad test)
PLAUSIBLE = {  # column -> (min, max) in the column's stated unit; outside => unit mismatch or bad data
    "t2m_c": (-60, 60), "rh2m_pct": (0, 100), "dewpoint_c": (-70, 50), "precip_mm": (0, 400),
    "sp_hpa": (300, 1100), "wind10m_ms": (0, 60), "gust10m_ms": (0, 100), "blh_m": (0, 6000),
    "ssrd_wm2": (0, 1500), "cloud_pct": (0, 100), "winddir10m_deg": (0, 360),
    "pm25_ugm3": (0, 1000), "pm25_max_ugm3": (0, 1000), "pm10_ugm3": (0, 2000), "no2_ugm3": (0, 2000), "co_ugm3": (0, 100000),
    "o3_ugm3": (0, 1000), "so2_ugm3": (0, 5000), "dust_ugm3": (0, 10000), "aod550": (0, 10),
}


def check_ranges(df: pd.DataFrame, cols: list[str] | None = None) -> list[str]:
    """Violations of PLAUSIBLE ranges (catches negative PM, K vs degC, mg vs ug, km/h vs m/s order-of-magnitude)."""
    out = []
    for c in cols or [c for c in PLAUSIBLE if c in df.columns]:
        lo, hi = PLAUSIBLE[c]
        bad = df[c].notna() & ((df[c] < lo) | (df[c] > hi))
        if bad.any():
            out.append(f"{c}: {int(bad.sum())} values outside [{lo},{hi}] (min {df[c].min():.4g}, max {df[c].max():.4g})")
    return out


def check_unique_keys(df: pd.DataFrame, keys: list[str]) -> list[str]:
    d = int(df.duplicated(keys).sum())
    return [f"{d} duplicated rows on {keys}"] if d else []


def check_required(df: pd.DataFrame, cols: list[str]) -> list[str]:
    miss = [c for c in cols if c not in df.columns]
    out = [f"missing columns {miss}"] if miss else []
    for c in ("place_id", "source_id", "source_group"):
        if c in df.columns and df[c].isna().any():
            out.append(f"null {c}")
    return out


def check_solar_noon_alignment(hourly: pd.DataFrame, tz: str, lon: float, tol_h: float = 1.5) -> list[str]:
    """Timezone-shift check: the hour of mean-max shortwave radiation, in LOCAL time, must be near local solar noon
    (12:00 - lon offset from the tz meridian is handled by tolerance via the equation lon/15 vs tz offset)."""
    t = pd.to_datetime(hourly["time_utc"], utc=True).dt.tz_convert(tz)
    off = t.dt.tz_localize(None).iloc[0] - pd.to_datetime(hourly["time_utc"], utc=True).dt.tz_localize(None).iloc[0]
    solar_noon_local = 12.0 - lon / 15.0 + off.total_seconds() / 3600.0
    g = hourly.assign(h=t.dt.hour).groupby("h")["ssrd_wm2"].mean()
    peak = float(g.idxmax())
    d = abs((peak - solar_noon_local + 12) % 24 - 12)
    return [f"{tz}: radiation peaks at local hour {peak:.0f}, expected ~{solar_noon_local:.1f} (|diff| {d:.1f} h) => timezone shift"] if d > tol_h else []


def pm25_class_epa_2024(x: float) -> str:
    """US EPA AQI category by PM2.5 (24-h, ug/m3), 2024 breakpoints (40 CFR 58 App. G Table 2, amended 2024-05-06)."""
    x = float(x)
    for hi, name in [(9.0, "Good"), (35.4, "Moderate"), (55.4, "Unhealthy for Sensitive Groups"),
                     (125.4, "Unhealthy"), (225.4, "Very Unhealthy")]:
        if x <= hi + 1e-9:
            return name
    return "Hazardous"
