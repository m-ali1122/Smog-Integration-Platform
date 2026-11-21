#!/usr/bin/env python
"""Build data/places.csv from the Open-Meteo geocoding API (GeoNames-based). Cached raw JSON; idempotent."""
import argparse, json
import pandas as pd
from lib.datalib import Manifest, http_get, sha256_bytes, PLACES_CSV

URL = "https://geocoding-api.open-meteo.com/v1/search"
# (place_id, name, ISO2, expected admin1 substring, role) -- admin1 check guards against cross-province name traps
PLACES = [
    ("PAK/punjab/lahore", "Lahore", "PK", "Punjab", "primary"),
    ("PAK/islamabad/islamabad", "Islamabad", "PK", "Islamabad", "pakistan"),
    ("PAK/punjab/rawalpindi", "Rawalpindi", "PK", "Punjab", "pakistan"),
    ("PAK/punjab/faisalabad", "Faisalabad", "PK", "Punjab", "pakistan"),
    ("PAK/punjab/gujranwala", "Gujranwala", "PK", "Punjab", "pakistan"),
    ("PAK/punjab/multan", "Multan", "PK", "Punjab", "pakistan"),
    ("PAK/khyber-pakhtunkhwa/peshawar", "Peshawar", "PK", "Khyber", "pakistan"),
    ("PAK/sindh/karachi", "Karachi", "PK", "Sindh", "pakistan"),
    ("PAK/punjab/sialkot", "Sialkot", "PK", "Punjab", "pakistan"),
    ("IND/delhi/delhi", "Delhi", "IN", "Delhi", "igp"),
    ("IND/punjab/amritsar", "Amritsar", "IN", "Punjab", "igp"),
    ("IND/punjab/ludhiana", "Ludhiana", "IN", "Punjab", "igp"),
    ("IND/uttar-pradesh/kanpur", "Kanpur", "IN", "Uttar Pradesh", "igp"),
    ("IND/west-bengal/kolkata", "Kolkata", "IN", "West Bengal", "igp"),
    ("BGD/dhaka/dhaka", "Dhaka", "BD", "Dhaka", "igp"),
    ("NPL/bagmati/kathmandu", "Kathmandu", "NP", "Bagmati", "igp"),
    ("CHN/beijing/beijing", "Beijing", "CN", "Beijing", "global_benchmark"),
    ("MEX/ciudad-de-mexico/mexico-city", "Mexico City", "MX", "Mexico City", "global_benchmark"),
]


def pick(results: list[dict], admin1: str) -> dict:
    ok = [r for r in results if admin1.lower() in (r.get("admin1") or "").lower() or
          admin1.lower() in (r.get("name") or "").lower()]
    pool = ok or []
    if not pool:
        raise SystemExit(f"no admin1 match for {admin1!r}: {[ (r['name'], r.get('admin1')) for r in results]}")
    return max(pool, key=lambda r: (r.get("population") or 0))


def main() -> None:
    argparse.ArgumentParser(description=__doc__).parse_args()
    man = Manifest("geocoding", "GeoNames data CC BY 4.0 (via Open-Meteo geocoding API)",
                   "https://creativecommons.org/licenses/by/4.0/")
    rows = []
    for pid, name, cc, adm, role in PLACES:
        rel = f"{pid.replace('/', '__')}.json"
        f = man.dir / rel
        params = {"name": name, "count": 20, "language": "en", "countryCode": cc}
        if man.has(rel):
            data = json.loads(f.read_text())
        else:
            r = http_get(URL, params); r.raise_for_status()
            f.write_bytes(r.content); data = r.json()
            man.add(rel, URL, params, sha256_bytes(r.content))
        g = pick(data["results"], adm)
        rows.append(dict(place_id=pid, name=name, country_iso3=pid.split("/")[0], role=role,
                         lat=round(g["latitude"], 4), lon=round(g["longitude"], 4), elevation_m=g.get("elevation"),
                         timezone=g["timezone"], admin1=g.get("admin1"), population=g.get("population"),
                         geonames_id=g["id"], geonames_url=f"https://www.geonames.org/{g['id']}",
                         source_url=f"{URL}?name={name}&countryCode={cc}"))
    df = pd.DataFrame(rows)
    assert df.place_id.is_unique
    df.to_csv(PLACES_CSV, index=False)
    print(df[["place_id", "lat", "lon", "timezone", "admin1", "geonames_id"]].to_string())


if __name__ == "__main__":
    main()
