"""Shared helpers for the corpus pipeline (scripts/10-13, tests). Pure functions, no network."""
from __future__ import annotations

import re
import unicodedata
from functools import lru_cache
from pathlib import Path

import yaml

BUCKETS_YAML = Path(__file__).resolve().parent / "queries" / "buckets.yaml"

PREPRINT_VENUE_PAT = re.compile(r"discussions|preprint|arxiv|research square|ssrn|biorxiv|medrxiv|eartharxiv|essoar", re.I)


# ---------- config ----------
@lru_cache(maxsize=1)
def load_config() -> dict:
    return yaml.safe_load(BUCKETS_YAML.read_text(encoding="utf-8"))


# ---------- text ----------
def rebuild_abstract(inv: dict | None) -> str | None:
    """Rebuild abstract from OpenAlex abstract_inverted_index. None when absent (never invent)."""
    if not inv:
        return None
    pos: dict[int, str] = {}
    for word, idxs in inv.items():
        for i in idxs:
            pos[i] = word
    if not pos:
        return None
    return " ".join(pos[i] for i in sorted(pos))


def norm_doi(doi: str | None) -> str | None:
    if not doi:
        return None
    d = doi.strip().lower()
    d = re.sub(r"^https?://(dx\.)?doi\.org/", "", d)
    return d or None


def norm_title(t: str | None) -> str:
    if not t:
        return ""
    t = unicodedata.normalize("NFKD", t).lower()
    t = re.sub(r"<[^>]+>", " ", t)
    t = re.sub(r"[^a-z0-9]+", " ", t)
    return t.strip()


@lru_cache(maxsize=4096)
def _term_re(term: str) -> re.Pattern:
    esc = re.escape(term)
    if len(term) <= 4 or term.isupper() or re.fullmatch(r"[A-Z0-9\-\. ]+", term):
        # acronym-like: case-sensitive, whole token (allow trailing plural s)
        return re.compile(rf"(?<![A-Za-z0-9]){esc}s?(?![A-Za-z0-9])")
    # word-start match, case-insensitive (allows suffixes: rain->rainfall, inversion->inversions)
    return re.compile(rf"(?<![A-Za-z0-9]){esc}", re.I)


def match_terms(text: str | None, terms: list[str]) -> list[str]:
    if not text:
        return []
    return [t for t in terms if _term_re(t).search(text)]


# ---------- bucket + region matching ----------
def bucket_match(title: str | None, abstract: str | None) -> tuple[dict[str, list[str]], dict[str, dict]]:
    """Return (bucket_hits {bucket:[driver terms]}, detail {bucket:{d_abs,d_title,o_abs,o_title,bscore}}).
    A bucket qualifies only if >=1 driver term AND >=1 outcome term hit in title+abstract."""
    cfg = load_config()
    full = f"{title or ''}. {abstract or ''}"
    hits: dict[str, list[str]] = {}
    detail: dict[str, dict] = {}
    for b, spec in cfg["buckets"].items():
        d_all = match_terms(full, spec["driver_terms"])
        o_all = match_terms(full, spec["outcome_terms"])
        if not d_all or not o_all:
            continue
        d_t = match_terms(title, spec["driver_terms"])
        o_t = match_terms(title, spec["outcome_terms"])
        hits[b] = d_all
        detail[b] = {"d": len(d_all), "d_title": len(d_t), "o": len(o_all), "o_title": len(o_t),
                     "bscore": len(d_all) + len(d_t) + 0.5 * (len(o_all) + len(o_t))}
    return hits, detail


def pick_primary(detail: dict[str, dict]) -> str | None:
    """Highest bucket score; B12 (region overlay) only primary when nothing else qualifies."""
    if not detail:
        return None
    pool = {b: v for b, v in detail.items() if b != "B12"} or detail
    return sorted(pool, key=lambda b: (-pool[b]["bscore"], b))[0]


def region_tags(title: str | None, abstract: str | None) -> list[str]:
    cfg = load_config()["regions"]
    full = f"{title or ''}. {abstract or ''}"
    return [tag for tag, terms in cfg.items() if match_terms(full, terms)]


def s_region(tags: list[str]) -> int:
    if "pakistan" in tags:
        return 10
    if "igp_south_asia" in tags:
        return 8
    if "other_high_smog" in tags:
        return 6
    if "other_region" in tags:
        return 4
    return 5  # global or mechanism-only


# ---------- relevance stage A ----------
def relevance_stage_a(title: str | None, abstract: str | None) -> tuple[float, str | None, dict]:
    """Stage A (<=15). Needs a driver AND an outcome term (same bucket). Title hits count double.
    Returns (score, best_bucket, detail). 0 when no outcome term or no driver term."""
    _, detail = bucket_match(title, abstract)
    if not detail:
        return 0.0, None, {}
    best = pick_primary(detail)
    best_score = 0.0
    for b, v in detail.items():
        drv = min(1.0, (v["d"] + v["d_title"]) / 4.0)
        out = min(1.0, (v["o"] + v["o_title"]) / 3.0)
        sc = 15.0 * (0.6 * drv + 0.4 * out)
        v["stage_a"] = round(sc, 2)
        best_score = max(best_score, sc)
    # use the primary bucket's stage-A, but never below the best-scoring qualifying bucket's minus nothing:
    return round(detail[best]["stage_a"] if best else 0.0, 2), best, detail


# ---------- method (abstract keywords, <=10) ----------
_QUANT = r"time[- ]series|regression|correlat|statistical analys|causal|granger|pcmci|sensitivity (?:run|simulation|experiment)|simulat|observation|measurement|machine learning|random forest|model(?:l)?ing|wrf|cmaq|hysplit|reanalysis|satellite|in[- ]situ|monitoring (?:data|station)|field campaign|source apportionment|positive matrix|multivariate|generalized additive|attribution"
_MULTI = r"(?:19|20)\d\d\s*(?:-|–|—|to)\s*(?:19|20)\d\d|\b\d{1,2}[- ]years?\b|multi[- ]?year|decade|long[- ]term|annual trend|seasonal"
_DATA = r"data availability|code availability|publicly available|open[- ]source|openly available|github|zenodo|figshare|dataset is available|data are available|supplementary data"
_THRESH = r"threshold|episode|exceed|critical value|cut-?off|haze event|pollution event|hazardous|heavily polluted|days with|AQI (?:above|over)|NAAQS|WHO guideline"


def s_method(abstract: str | None, title: str | None = None) -> int:
    text = f"{title or ''}. {abstract or ''}"
    if not abstract:
        return 0
    s = 0
    if re.search(_QUANT, text, re.I):
        s += 4
    if re.search(_MULTI, text, re.I):
        s += 2
    if re.search(_DATA, text, re.I):
        s += 2
    if re.search(_THRESH, text, re.I):
        s += 2
    return s


def s_recency(year: int | None) -> int:
    if not year:
        return 1
    return 5 if year >= 2020 else 4 if year >= 2015 else 3 if year >= 2010 else 2 if year >= 2005 else 1


def s_venue_from_quartile(q: str | None) -> int:
    return {"Q1": 25, "Q2": 16, "Q3": 8}.get(q or "", 3)


# ---------- dedupe ----------
def is_preprint_venue(venue_name: str | None) -> bool:
    return bool(venue_name and PREPRINT_VENUE_PAT.search(venue_name))


def dedupe(records: list[dict]) -> list[dict]:
    """Deduplicate by DOI, then normalised title (+ year within 1). Preprint vs published -> keep published.
    Adds 'dup_ids' (list of collapsed openalex ids) to survivors. Input dicts need openalex_id, doi, title, year,
    venue_name, cited_by_count, abstract."""

    def rank(r: dict) -> tuple:
        return (0 if is_preprint_venue(r.get("venue_name")) else 1,
                1 if r.get("abstract") else 0,
                r.get("cited_by_count") or 0,
                -int(str(r.get("openalex_id", "W0")).lstrip("W") or 0))

    def collapse(groups: dict[object, list[dict]]) -> list[dict]:
        out = []
        for g in groups.values():
            g = sorted(g, key=rank, reverse=True)
            keep = dict(g[0])
            dups = list(keep.get("dup_ids") or [])
            for o in g[1:]:
                dups.append(o["openalex_id"])
                dups.extend(o.get("dup_ids") or [])
            keep["dup_ids"] = sorted(set(dups))
            out.append(keep)
        return out

    by_doi: dict[object, list[dict]] = {}
    for i, r in enumerate(records):
        d = norm_doi(r.get("doi"))
        by_doi.setdefault(d if d else ("nodoi", i), []).append(r)
    step1 = collapse(by_doi)

    by_title: dict[object, list[dict]] = {}
    for r in step1:
        nt = norm_title(r.get("title"))
        if len(nt) < 20:
            by_title.setdefault(("short", r["openalex_id"]), []).append(r)
            continue
        placed = False
        for key in by_title:
            if isinstance(key, tuple) and key[0] == nt:
                if abs((r.get("year") or 0) - key[1]) <= 1:
                    by_title[key].append(r)
                    placed = True
                    break
        if not placed:
            by_title[(nt, r.get("year") or 0)] = [r]
    out = collapse(by_title)
    return sorted(out, key=lambda r: r["openalex_id"])
