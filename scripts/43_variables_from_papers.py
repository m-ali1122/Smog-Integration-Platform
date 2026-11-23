#!/usr/bin/env python
"""Mine corpus/text (rel>=2 papers) for smog driver/outcome variables and the datasets papers say they used.

Outputs (data/derived/, small): variable_evidence.json (candidate quotes with page) and dataset_mentions.csv.
data/VARIABLES.md and data/SOURCES_FROM_PAPERS.md are written from these by scripts/43b_write_variables_md.py
after the quotes are read and checked by a person/agent. Quotes are NFKC + whitespace-collapsed only.
"""
from __future__ import annotations
import csv, json, re, sys, unicodedata
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pandas as pd
from lib.paths import CORPUS_TEXT, DATA_DERIVED, SCORING, CORPUS

VARS = {
    "blh": r"(boundary[- ]layer (height|depth|thickness)|mixing (layer )?(height|depth)|\bPBLH?\b|\bBLH\b|\bMLH\b)",
    "wind_speed": r"wind[- ]speeds?",
    "wind_direction": r"wind[- ]direction",
    "rh": r"relative humidity|\bRH\b",
    "temperature": r"(air |surface |ambient )?temperature",
    "inversion": r"(temperature|thermal) inversions?|inversion layer",
    "precipitation": r"precipitation|rainfall|wet (scavenging|deposition)|washout",
    "surface_pressure": r"(surface|sea[- ]level|atmospheric) pressure",
    "solar_radiation": r"(solar|shortwave|short-wave) radiation|insolation|radiative forcing",
    "dew_point": r"dew[- ]?point",
    "cloud_cover": r"cloud (cover|fraction)",
    "visibility": r"visibility",
    "pm25": r"PM\s?2[.·]?5|PM2\.5|fine particulate",
    "pm10": r"PM\s?10\b|PM10",
    "aod": r"aerosol optical (depth|thickness)|\bAOD\b",
    "no2": r"NO\s?2\b|NO₂|nitrogen dioxide",
    "co": r"carbon monoxide|\bCO\b",
    "o3": r"\bO\s?3\b|O₃|ozone",
    "so2": r"SO\s?2\b|SO₂|sulfur dioxide|sulphur dioxide",
    "fire": r"(fire|burn(ing)?) (counts?|radiative power|hotspots?|events?|activity)|\bFRP\b|crop[- ]residue burning|stubble burning|biomass burning|agricultural burning",
    "dust": r"\bdust\b|dust storms?",
}
CONTEXT = re.compile(r"PM\s?2|PM\s?10|haze|smog|air (pollution|quality)|aerosol|pollutant|particulate|fog", re.I)
REL = re.compile(r"correlat|influenc|affect|increas|decreas|accumulat|disperse|dispersion|favou?r|associated|negative|positive|control|driv|leads? to|due to|enhanc|reduc|stagnan|stable|promot|inhibit|contribut", re.I)

DATASETS = {
    "ERA5": r"\bERA-?5\b", "ERA-Interim": r"ERA-?Interim", "MERRA-2": r"MERRA-?2|\bMERRA\b", "NCEP/NCAR reanalysis": r"NCEP[/ -]?NCAR|NCEP/DOE|\bNCEP\b",
    "CAMS": r"\bCAMS\b|Copernicus Atmosphere", "GFS/GDAS": r"\bGFS\b|\bGDAS\b", "WRF": r"\bWRF\b", "WRF-Chem": r"WRF-?Chem", "CMAQ": r"\bCMAQ\b", "GEOS-Chem": r"GEOS-?Chem",
    "HYSPLIT": r"HYSPLIT", "MODIS": r"\bMODIS\b", "MAIAC": r"\bMAIAC\b", "VIIRS": r"\bVIIRS\b", "CALIPSO/CALIOP": r"CALIPSO|CALIOP", "OMI": r"\bOMI\b",
    "TROPOMI/Sentinel-5P": r"TROPOMI|Sentinel-?5P", "AERONET": r"AERONET", "NASA FIRMS": r"\bFIRMS\b", "CPCB (India)": r"\bCPCB\b|Central Pollution Control Board",
    "US Embassy/AirNow": r"US (Embassy|Consulate)|U\.S\. (Embassy|Consulate)|AirNow", "OpenAQ": r"OpenAQ", "PurpleAir": r"PurpleAir", "AQS (US EPA)": r"\bAQS\b|Air Quality System",
    "SUPARCO/Pak-EPA": r"SUPARCO|Pak-?EPA|Punjab (EPA|Environmental Protection)", "IQAir": r"IQAir|AirVisual", "CNEMC (China)": r"CNEMC|China National Environmental Monitoring",
    "Himawari": r"Himawari", "GPM/TRMM": r"\bGPM\b|\bTRMM\b|IMERG", "MERRA-2 aerosol/GOCART": r"GOCART", "ECMWF": r"ECMWF", "AIRS": r"\bAIRS\b", "DMSP/VIIRS night lights": r"night[- ]?time lights|DMSP",
}


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKC", s)
    s = re.sub(r"-\n", "", s)  # de-hyphenate line breaks only for matching ease; marked in report
    return re.sub(r"\s+", " ", re.sub(r"[\x00-\x08\x0b-\x1f\x7f]", "", s)).strip()


def sentences(t: str):
    for m in re.finditer(r"[^.!?]*?(?:[.!?](?=\s+[A-Z\[(])|$)", t):
        s = m.group(0).strip()
        if s:
            yield s


def main() -> None:
    j = pd.read_csv(SCORING / "judged.csv")
    rel = j[j.rel >= 2][["openalex_id", "rel", "title", "primary_bucket"]]
    cand = pd.read_parquet(CORPUS / "candidates.parquet")[["openalex_id", "doi", "year"]]
    meta = rel.merge(cand, on="openalex_id", how="left").set_index("openalex_id")
    cre = {k: re.compile(v, re.I if k not in ("rh",) else 0) for k, v in VARS.items()}
    dre = {k: re.compile(v) for k, v in DATASETS.items()}
    ev = defaultdict(list); ds_papers = defaultdict(set); ds_count = Counter(); vcount = defaultdict(set)
    missing = 0
    for pid in meta.index:
        f = CORPUS_TEXT / f"{pid}.jsonl"
        if not f.exists():
            missing += 1; continue
        for line in f.open():
            pg = json.loads(line); text = norm(pg["text"])
            for k, rx in dre.items():
                n = len(rx.findall(text))
                if n:
                    ds_papers[k].add(pid); ds_count[k] += n
            for s in sentences(text):
                if not (60 <= len(s) <= 420):
                    continue
                if not (CONTEXT.search(s) and REL.search(s)):
                    continue
                for k, rx in cre.items():
                    if rx.search(s):
                        vcount[k].add(pid)
                        sc = len(REL.findall(s)) + (2 if re.search(r"PM\s?2|haze|smog", s, re.I) else 0) + (1 if meta.loc[pid, "rel"] == 3 else 0)
                        ev[k].append(dict(openalex_id=pid, page=pg["page"], quote=s, score=sc))
    out = {}
    for k, lst in ev.items():
        best = {}
        for e in sorted(lst, key=lambda e: -e["score"]):
            best.setdefault(e["openalex_id"], e)  # one quote per paper
        top = list(best.values())[:25]
        for e in top:
            e["doi"] = meta.loc[e["openalex_id"], "doi"]; e["title"] = meta.loc[e["openalex_id"], "title"]
        out[k] = dict(n_papers_with_driver_sentence=len(vcount[k]), top=top)
    DATA_DERIVED.mkdir(parents=True, exist_ok=True)
    (DATA_DERIVED / "variable_evidence.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
    with (DATA_DERIVED / "dataset_mentions.csv").open("w", newline="") as fh:
        w = csv.writer(fh); w.writerow(["dataset", "n_papers", "n_mentions", "n_papers_rel_ge2"])
        for k in sorted(DATASETS, key=lambda k: -len(ds_papers[k])):
            w.writerow([k, len(ds_papers[k]), ds_count[k], len(meta)])
    print("papers rel>=2:", len(meta), "missing text:", missing)
    for k in VARS:
        print(k, out.get(k, {}).get("n_papers_with_driver_sentence", 0))
    print({k: len(v) for k, v in sorted(ds_papers.items(), key=lambda kv: -len(kv[1]))})


if __name__ == "__main__":
    main()
