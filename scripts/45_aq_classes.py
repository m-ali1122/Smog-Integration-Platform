#!/usr/bin/env python
"""Write data/derived/aq_classes.csv (PM2.5 intensity classes from standards) after machine-checking numbers in cached official docs."""
from __future__ import annotations
import re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pandas as pd
from lib.paths import DATA_DERIVED, DATA_RAW, ONTOLOGY

EPA_URL = "https://www.ecfr.gov/current/title-40/part-58/appendix-Appendix%20G%20to%20Part%2058"
WHO_URL = "https://iris.who.int/handle/10665/345329"
NEQS_URL = "https://environment.gov.pk/SiteImage/Misc/files/Rules/SRO2010NEQSAirWaterNoise.pdf"
PEQS_NOTE = "corroborated by Punjab PEQS 2016 (ontology/cache/peqs_p-2.png per ontology/SOURCES.md s16)"


def flat(p: Path) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", p.read_text(errors="ignore")))


def main() -> None:
    cache = ONTOLOGY / "cache"
    epa_new = flat(DATA_RAW / "standards" / "ecfr_40cfr58_appG_current.xml").replace("—", "-")
    epa_old = flat(cache / "ecfr_appG_2024-05-01.html").replace("—", "-")
    who = flat(cache / "who_aqg2021.txt")
    rows = []

    def add(**k):
        rows.append(k)

    # US EPA AQI 2024 (in force from 2024-05-06): 24-h PM2.5, ug/m3
    for name, lo, hi, alo, ahi, txt in [("Good", 0.0, 9.0, 0, 50, "0.0-9.0"), ("Moderate", 9.1, 35.4, 51, 100, "9.1-35.4"),
                                       ("Unhealthy for Sensitive Groups", 35.5, 55.4, 101, 150, "35.5-55.4"),
                                       ("Unhealthy", 55.5, 125.4, 151, 200, "55.5-125.4"), ("Very Unhealthy", 125.5, 225.4, 201, 300, "125.5-225.4"),
                                       ("Hazardous", 225.5, None, 301, 500, "225.5+")]:
        assert txt in epa_new, f"EPA 2024 {txt} not in eCFR text"
        add(scheme="US_EPA_AQI_2024", version="40 CFR 58 App. G Table 2, amended 2024-05-06", pollutant="PM2.5", averaging="24-hour",
            class_name=name, lower_ugm3=lo, upper_ugm3=hi, aqi_lo=alo, aqi_hi=ahi, citation_url=EPA_URL,
            verified_in="data/raw/standards/ecfr_40cfr58_appG_current.xml (fetched 2026-11-05)", note="upper bound inclusive; AQI 500 at 325.4 ug/m3 (not used here)")
    # pre-2024 table (needed for AirNow/US Embassy AQI values published before 2024-05-06)
    for name, lo, hi, alo, ahi, txt in [("Good", 0.0, 12.0, 0, 50, "0.0-12.0"), ("Moderate", 12.1, 35.4, 51, 100, "12.1-35.4"),
                                       ("Unhealthy for Sensitive Groups", 35.5, 55.4, 101, 150, "35.5-55.4"), ("Unhealthy", 55.5, 150.4, 151, 200, "55.5-150.4"),
                                       ("Very Unhealthy", 150.5, 250.4, 201, 300, "150.5-250.4"), ("Hazardous", 250.5, None, 301, 500, "250.5-350.4")]:
        assert txt in epa_old, f"EPA pre-2024 {txt} not in eCFR 2024-05-01 text"
        add(scheme="US_EPA_AQI_pre2024", version="40 CFR 58 App. G Table 2, eCFR as of 2024-05-01", pollutant="PM2.5", averaging="24-hour",
            class_name=name, lower_ugm3=lo, upper_ugm3=hi, aqi_lo=alo, aqi_hi=ahi, citation_url=EPA_URL,
            verified_in="ontology/cache/ecfr_appG_2024-05-01.html", note="superseded; AirNow embassy AQI values before 2024-05-06 use this table. Store concentrations, not AQI.")
    # WHO AQG 2021 Table 0.1 PM2.5 (24-h, 99th percentile): classes = bands between targets
    assert re.search(r"PM2\.5, µg/m3 Annual 35 25 15 10 5 24-houra 75 50 37\.5 25 15", who), "WHO Table 0.1 PM2.5 row not found"
    for tag, bands in {"24-hour (99th percentile)": [("Above interim target 1 (>75)", 75, None), ("Interim target 1 band (50-75)", 50, 75),
                                                     ("Interim target 2 band (37.5-50)", 37.5, 50), ("Interim target 3 band (25-37.5)", 25, 37.5),
                                                     ("Interim target 4 band (15-25)", 15, 25), ("Meets AQG (<=15)", 0, 15)],
                       "annual": [("Above interim target 1 (>35)", 35, None), ("Interim target 1 band (25-35)", 25, 35), ("Interim target 2 band (15-25)", 15, 25),
                                  ("Interim target 3 band (10-15)", 10, 15), ("Interim target 4 band (5-10)", 5, 10), ("Meets AQG (<=5)", 0, 5)]}.items():
        for name, lo, hi in bands:
            add(scheme="WHO_AQG_2021", version="WHO global air quality guidelines 2021, Table 0.1", pollutant="PM2.5", averaging=tag, class_name=name,
                lower_ugm3=lo, upper_ugm3=hi, aqi_lo=None, aqi_hi=None, citation_url=WHO_URL, verified_in="ontology/cache/who_aqg2021.txt (Table 0.1 row)",
                note="band edges are the interim-target/AQG values; 24-h values are 99th percentile (3-4 exceedance days/yr). Boundary value belongs to the lower band.")
    # Pakistan NEQS (S.R.O. 1062(I)/2010): single limit, so classes are exceed / meet; read by eye from the gazette scan p.3206 (image ontology/cache/neqs_sro-2.png)
    for avg, lim in [("24-hour", 35), ("annual", 15), ("1-hour", 15)]:
        for name, lo, hi in [(f"Meets NEQS (<={lim})", 0, lim), (f"Exceeds NEQS (>{lim})", lim, None)]:
            add(scheme="Pakistan_NEQS_2013", version="S.R.O. 1062(I)/2010, limits effective 1 Jan 2013", pollutant="PM2.5", averaging=avg, class_name=name,
                lower_ugm3=lo, upper_ugm3=hi, aqi_lo=None, aqi_hi=None, citation_url=NEQS_URL,
                verified_in="ontology/cache/neqs_sro-2.png (Gazette of Pakistan 26 Nov 2010 Part II p.3206; read visually, scan has no text layer)",
                note="24-hour value to be met 98% of the year (footnote). " + PEQS_NOTE)
    df = pd.DataFrame(rows)
    df.to_csv(DATA_DERIVED / "aq_classes.csv", index=False)
    print(len(df), "rows;", df.scheme.value_counts().to_dict())


if __name__ == "__main__":
    main()
