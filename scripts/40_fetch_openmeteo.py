#!/usr/bin/env python
"""Fetch Open-Meteo historical weather (ERA5) and air-quality (CAMS) hourly data per place.

Idempotent + resumable: one raw JSON per place/date-chunk under data/raw/openmeteo_{archive,aq}/<place>/,
listed in MANIFEST.json (url, params, fetched_at, sha256, licence). Stops cleanly when the self-imposed
call budget is used (free tier: 600/min, 5000/h, 10000/day, non-commercial; we stay under ~50-80%).
Weighted calls (docs): max(1, n_vars/10) * max(1, days/14) -- we use that estimate.
"""
from __future__ import annotations
import argparse, json, sys, time
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lib.datalib import Manifest, http_get, load_places, sha256_bytes
from lib.paths import DATA_RAW

WEATHER_VARS = ["temperature_2m", "relative_humidity_2m", "dew_point_2m", "precipitation", "surface_pressure",
                "wind_speed_10m", "wind_direction_10m", "wind_gusts_10m", "boundary_layer_height",
                "shortwave_radiation", "cloud_cover"]
AQ_VARS = ["pm2_5", "pm10", "nitrogen_dioxide", "carbon_monoxide", "ozone", "sulphur_dioxide", "dust",
           "aerosol_optical_depth"]
SOURCES = {
    "weather": dict(src="openmeteo_archive", url="https://archive-api.open-meteo.com/v1/archive", vars=WEATHER_VARS,
                    extra={"models": "era5"}, start=date(2015, 1, 1), lag_days=6),
    "aq": dict(src="openmeteo_aq", url="https://air-quality-api.open-meteo.com/v1/air-quality", vars=AQ_VARS,
               extra={"domains": "cams_global"}, start=date(2022, 7, 1), lag_days=0),
}
CAPS = [(60, 300), (3600, 3000), (86400, 8000)]  # (window s, max weighted calls) -- ~50-80% of the free tier
BUDGET = DATA_RAW / "_openmeteo_budget.json"


def weight(nvars: int, days: int) -> float:
    return max(1.0, nvars / 10) * max(1.0, days / 14)


def budget_wait(w: float) -> bool:
    """Sleep if a short window is full; return False if the daily cap would be exceeded (stop run)."""
    while True:
        log = json.loads(BUDGET.read_text()) if BUDGET.exists() else []
        now = time.time()
        log = [e for e in log if now - e[0] < 86400]
        ok = True
        for win, cap in CAPS:
            used = sum(x for t, x in log if now - t < win)
            if used + w > cap:
                if win == 86400:
                    return False
                ok = False
        if ok:
            log.append([now, w]); BUDGET.parent.mkdir(parents=True, exist_ok=True)
            BUDGET.write_text(json.dumps(log)); return True
        time.sleep(15)


def chunks(start: date, end: date):
    y = start.year
    while True:
        s, e = max(start, date(y, 1, 1)), min(end, date(y, 12, 31))
        if s > end:
            return
        yield s, e
        y += 1


def covered_end(d: Path) -> date | None:
    ends = [date.fromisoformat(p.stem.split("_")[1]) for p in d.glob("*.json")]
    return max(ends) if ends else None


def run(kind: str, places: list[dict], dry: bool) -> tuple[int, int]:
    cfg = SOURCES[kind]
    man = Manifest(cfg["src"], "CC BY 4.0 (Open-Meteo; ERA5/CAMS underlying: Copernicus licence)",
                   "https://open-meteo.com/en/license")
    end = date.today() - timedelta(days=cfg["lag_days"])
    done = skipped = 0
    for p in places:
        pdir = man.dir / p["place_id"].replace("/", "__")
        pdir.mkdir(exist_ok=True)
        have = covered_end(pdir)
        start = cfg["start"] if have is None else have + timedelta(days=1)
        if start > end:
            skipped += 1; continue
        for s, e in chunks(start, end):
            rel = f"{pdir.name}/{s}_{e}.json"
            if man.has(rel):
                continue
            params = dict(latitude=p["lat"], longitude=p["lon"], start_date=str(s), end_date=str(e),
                          hourly=",".join(cfg["vars"]), timeformat="unixtime", timezone="UTC", **cfg["extra"])
            w = weight(len(cfg["vars"]), (e - s).days + 1)
            if dry:
                print("would fetch", rel, "weight", round(w, 1)); continue
            if not budget_wait(w):
                print(f"daily budget reached before {rel}; rerun later to resume"); return done, skipped
            r = http_get(cfg["url"], params)
            if r.status_code != 200:
                print(f"FAILED {rel}: HTTP {r.status_code} {r.text[:200]}")
                if "limit" in r.text.lower():
                    return done, skipped
                continue
            (man.dir / rel).write_bytes(r.content)
            man.add(rel, cfg["url"], params, sha256_bytes(r.content), weight=round(w, 2))
            done += 1
            print(f"ok {rel} (w={w:.1f})", flush=True)
            time.sleep(1.5)
    return done, skipped


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--kind", choices=["weather", "aq", "both"], default="both")
    ap.add_argument("--place", help="restrict to place_id prefix")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    places = load_places().to_dict("records")
    if a.place:
        places = [p for p in places if p["place_id"].startswith(a.place)]
    for kind in (["aq", "weather"] if a.kind == "both" else [a.kind]):
        d, s = run(kind, places, a.dry_run)
        print(f"{kind}: fetched {d} chunks, up-to-date places {s}")


if __name__ == "__main__":
    main()
