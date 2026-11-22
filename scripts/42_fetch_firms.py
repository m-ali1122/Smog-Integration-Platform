#!/usr/bin/env python
"""Fetch NASA FIRMS VIIRS S-NPP (375 m) yearly country archives -- keyless static files, no MAP_KEY.

URL: https://firms.modaps.eosdis.nasa.gov/data/country/viirs-snpp/<year>/viirs-snpp_<year>_<Country>.csv
(Standard-quality archive; the latest year available lags ~months.) India files are 40-50 MB/yr: we stream
them and keep only rows inside a western-IGP box (lat 25-34, lon 71-81); the sha256 recorded is of the FULL
stream. Pakistan, Bangladesh, Nepal are stored whole. Idempotent/resumable.
"""
from __future__ import annotations
import argparse, hashlib, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lib.datalib import HEADERS, Manifest
import requests

BASE = "https://firms.modaps.eosdis.nasa.gov/data/country/viirs-snpp/{y}/viirs-snpp_{y}_{c}.csv"
BOX = (25.0, 34.0, 71.0, 81.0)  # lat_min, lat_max, lon_min, lon_max (India only)
COUNTRIES = ["Pakistan", "India", "Bangladesh", "Nepal"]


def fetch(url: str, dest: Path, box: tuple | None) -> tuple[str, int, int]:
    h, n_all, n_keep = hashlib.sha256(), 0, 0
    tmp = dest.with_suffix(".part")
    with requests.get(url, headers=HEADERS, stream=True, timeout=300) as r, tmp.open("w") as out:
        r.raise_for_status()
        buf = b""
        header = True
        for chunk in r.iter_content(1 << 20):
            h.update(chunk); buf += chunk
            lines = buf.split(b"\n"); buf = lines.pop()
            for ln in lines:
                s = ln.decode()
                if header:
                    out.write(s + "\n"); header = False; continue
                n_all += 1
                if box is None:
                    out.write(s + "\n"); n_keep += 1; continue
                la, lo = float(s.split(",")[0]), float(s.split(",")[1])
                if box[0] <= la <= box[1] and box[2] <= lo <= box[3]:
                    out.write(s + "\n"); n_keep += 1
        if buf.strip():
            raise RuntimeError("file did not end with newline; refusing partial row")
    tmp.replace(dest)
    return h.hexdigest(), n_all, n_keep


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--years", default="2015-2025")
    a = ap.parse_args()
    y0, y1 = map(int, a.years.split("-"))
    man = Manifest("firms_viirs_snpp", "NASA open data policy (full and open sharing); cite FIRMS/LANCE",
                   "https://www.earthdata.nasa.gov/engage/open-data-services-software-policies/data-information-policy")
    ok = skipped = failed = 0
    for c in COUNTRIES:
        for y in range(y0, y1 + 1):
            rel = f"{c}/{y}.csv"
            if man.has(rel):
                skipped += 1; continue
            (man.dir / c).mkdir(exist_ok=True)
            url = BASE.format(y=y, c=c)
            try:
                sha, n_all, n_keep = fetch(url, man.dir / rel, BOX if c == "India" else None)
            except Exception as e:
                print("FAILED", url, repr(e)); failed += 1; continue
            man.add(rel, url, None, sha, sha256_scope="full upstream stream", rows_upstream=n_all, rows_kept=n_keep,
                    filter=f"bbox lat/lon {BOX}" if c == "India" else "none")
            ok += 1; print("ok", rel, n_all, n_keep, flush=True)
    print(f"ok {ok} skipped {skipped} failed {failed}")


if __name__ == "__main__":
    main()
