#!/usr/bin/env python
"""Fetch US Department of State embassy/consulate hourly PM2.5 history from the public AirNow-Tech S3 bucket.

Keyless, public listing: https://s3-us-west-1.amazonaws.com/files.airnowtech.org/?prefix=airnow/EmbassyHistorical/
Per site we take every PM2.5 YTD file (full year) and, for years without a YTD file, the MTD files.
Raw CSV kept untouched under data/raw/airnow_state/<Folder>/ with MANIFEST.json. Idempotent/resumable.
"""
from __future__ import annotations
import argparse, re, sys, xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lib.datalib import Manifest, http_get, sha256_bytes

BUCKET = "https://s3-us-west-1.amazonaws.com/files.airnowtech.org/"
PREFIX = "airnow/EmbassyHistorical/"
# AirNow folder -> place_id (the monitor is on the embassy/consulate grounds in that city)
SITES = {"Lahore": "PAK/punjab/lahore", "Islamabad": "PAK/islamabad/islamabad", "Karachi": "PAK/sindh/karachi",
         "Peshawar": "PAK/khyber-pakhtunkhwa/peshawar", "NewDelhi": "IND/delhi/delhi", "Kolkata": "IND/west-bengal/kolkata",
         "Dhaka": "BGD/dhaka/dhaka", "PhoraDurbarKathmandu": "NPL/bagmati/kathmandu", "Beijing": "CHN/beijing/beijing"}


def list_keys(folder: str) -> list[str]:
    keys, marker = [], ""
    while True:
        r = http_get(BUCKET, {"prefix": f"{PREFIX}{folder}/", "marker": marker}); r.raise_for_status()
        root = ET.fromstring(r.content); ns = {"s": root.tag.split("}")[0][1:]}
        ks = [e.text for e in root.findall("s:Contents/s:Key", ns)]
        keys += ks
        if root.findtext("s:IsTruncated", namespaces=ns) != "true" or not ks:
            return keys
        marker = ks[-1]


def select(keys: list[str]) -> list[str]:
    pm = [k for k in keys if "_PM2.5_" in k]
    ytd_years = {re.search(r"_(\d{4})_YTD", k).group(1) for k in pm if k.endswith("_YTD.csv")}
    out = []
    for k in pm:
        m = re.search(r"_(\d{4})_(\d{2}_MTD|YTD)\.csv$", k)
        if not m:
            continue
        if k.endswith("_YTD.csv") or m.group(1) not in ytd_years:
            out.append(k)
    return sorted(out)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__); ap.parse_args()
    man = Manifest("airnow_state", "US federal government work (State Dept / EPA AirNow); no explicit licence text on the bucket; "
                   "AirNow disclaimer: data not fully validated, not for regulatory use",
                   "https://www.airnow.gov/about-the-data/")
    ok = skipped = failed = 0
    for folder in SITES:
        keys = select(list_keys(folder))
        print(folder, len(keys), "files")
        for k in keys:
            rel = f"{folder}/{k.rsplit('/', 1)[1]}"
            if man.has(rel):
                skipped += 1; continue
            r = http_get(BUCKET + k)
            if r.status_code != 200:
                print("FAILED", k, r.status_code); failed += 1; continue
            (man.dir / folder).mkdir(exist_ok=True)
            (man.dir / rel).write_bytes(r.content)
            man.add(rel, BUCKET + k, None, sha256_bytes(r.content), place_id=SITES[folder])
            ok += 1
    print(f"ok {ok} skipped {skipped} failed {failed}")


if __name__ == "__main__":
    main()
