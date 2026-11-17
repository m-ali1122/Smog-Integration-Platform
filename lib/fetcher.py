"""Per-paper acquisition logic: candidate sources -> download -> validate -> manifest row."""
from __future__ import annotations

import csv
import hashlib
import re
import json
import os
import threading
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

from lib import paths
from lib.fetchlib import (MANIFEST_COLS, VERSION_RANK, FetchError, Http, load_json, atomic_write, norm_doi,
                          norm_id, normalize_version, pdf_links_from_html, looks_blocked, validate_pdf, is_transient)

PW_COLS = ["openalex_id", "doi", "title", "venue", "publisher", "total", "doi_url", "manual_lookup_hint"]
KEYS = {k: os.environ.get(k, "") for k in ("CORE_API_KEY", "ELSEVIER_API_KEY", "SPRINGER_API_KEY", "OPENALEX_API_KEY")}
BLOCKING = {"http_401", "http_403", "html_no_pdf_link", "html_blocked"}  # => treated as paywalled, not failed


@dataclass
class Cand:
    url: str
    kind: str            # publisher_oa|repository|pmc|arxiv|semantic_scholar|core|tdm_api
    version: str = "unknown"
    license: str = ""
    headers: dict | None = None
    landing: bool = False


def kind_from_url(u: str, default: str = "repository") -> str:
    h = urlparse(u).netloc.lower()
    if "ncbi.nlm.nih.gov" in h or "europepmc.org" in h:
        return "pmc"
    if "arxiv.org" in h:
        return "arxiv"
    return default


def openalex_candidates(http: Http, wid: str, row: dict, cache: dict) -> list[Cand]:
    locs = cache.get("openalex")
    if locs is None:
        params = {"select": "id,doi,open_access,best_oa_location,locations"}
        if KEYS["OPENALEX_API_KEY"]:
            params["api_key"] = KEYS["OPENALEX_API_KEY"]
        w = http.get_json(f"https://api.openalex.org/works/{wid}", params=params) or {}
        locs = [l for l in (w.get("locations") or []) if l.get("is_oa") or l.get("pdf_url")]
        b = w.get("best_oa_location")
        if b:
            locs.insert(0, b)
        cache["openalex"] = locs
    out: list[Cand] = []
    for l in locs:
        src = (l.get("source") or {}).get("type") or ""
        k = "publisher_oa" if src == "journal" else "repository"
        k = kind_from_url(l.get("pdf_url") or l.get("landing_page_url") or "", k)
        v, lic = normalize_version(l.get("version")), l.get("license") or ""
        if l.get("pdf_url"):
            out.append(Cand(l["pdf_url"], k, v, lic))
        elif l.get("landing_page_url"):
            out.append(Cand(l["landing_page_url"], k, v, lic, landing=True))
    return out


def input_candidates(row: dict) -> list[Cand]:
    out: list[Cand] = []
    if row.get("best_oa_pdf_url"):
        out.append(Cand(row["best_oa_pdf_url"], kind_from_url(row["best_oa_pdf_url"], "publisher_oa")))
    raw = row.get("oa_urls")
    try:
        lst = json.loads(raw) if isinstance(raw, str) and raw.strip() else (list(raw) if raw is not None and not isinstance(raw, str) else [])
    except ValueError:
        lst = []
    for x in lst:
        if isinstance(x, str):
            out.append(Cand(x, kind_from_url(x)))
        elif isinstance(x, dict):
            u = x.get("pdf_url") or x.get("url") or x.get("landing_page_url")
            if u:
                out.append(Cand(u, kind_from_url(u), normalize_version(x.get("version")), x.get("license") or "",
                                landing=not x.get("pdf_url")))
    return out


def s2_path(s2_dir: Path | None, doi: str) -> Path | None:
    return s2_dir / (hashlib.sha1(doi.encode()).hexdigest() + ".json") if s2_dir else None


def s2_prefetch(http: Http, dois: list[str], s2_dir: Path, chunk: int = 200, log=print) -> int:
    """Batch Semantic Scholar lookup (POST /paper/batch) for DOIs not yet cached on disk. A DOI S2 does not know is
    cached as {}. A transient failure caches nothing (the per-paper path retries later). Returns DOIs fetched."""
    s2_dir.mkdir(parents=True, exist_ok=True)
    todo = [d for d in dict.fromkeys(dois) if d and not s2_path(s2_dir, d).exists()]
    got = 0
    for i in range(0, len(todo), chunk):
        part = todo[i:i + chunk]
        try:
            res = http.post_json("https://api.semanticscholar.org/graph/v1/paper/batch",
                                 {"ids": [f"DOI:{d}" for d in part]},
                                 params={"fields": "openAccessPdf,externalIds"})
        except FetchError as e:
            log(f"s2 prefetch chunk {i // chunk} skipped: {e.reason}")
            continue
        if not isinstance(res, list) or len(res) != len(part):
            log("s2 prefetch: unexpected response shape, skipped")
            continue
        for d, rec in zip(part, res):
            atomic_write(s2_path(s2_dir, d), json.dumps(rec or {}))
            got += 1
    return got


def s2_candidates(http: Http, doi: str, cache: dict, s2_dir: Path | None = None) -> tuple[list[Cand], str]:
    """Returns (cands, arxiv_id). Disk cache (corpus/raw/s2) first, else a single lookup (cached only on success)."""
    if "s2" not in cache:
        sp = s2_path(s2_dir, doi)
        if sp is not None and sp.exists():
            cache["s2"] = load_json(sp, {})
        else:
            cache["s2"] = http.get_json(f"https://api.semanticscholar.org/graph/v1/paper/DOI:{doi}",
                                        params={"fields": "openAccessPdf,externalIds"}) or {}
            if sp is not None:
                s2_dir.mkdir(parents=True, exist_ok=True)
                atomic_write(sp, json.dumps(cache["s2"]))
    d = cache["s2"]
    oap = d.get("openAccessPdf") or {}
    c = []
    if oap.get("url"):
        c.append(Cand(oap["url"], "semantic_scholar", "unknown", oap.get("license") or ""))
    return c, (d.get("externalIds") or {}).get("ArXiv") or ""


def epmc_candidates(http: Http, doi: str, cache: dict) -> list[Cand]:
    if "epmc" not in cache:
        d = http.get_json("https://www.ebi.ac.uk/europepmc/webservices/rest/search",
                          params={"query": f'DOI:"{doi}"', "format": "json", "resultType": "core"}) or {}
        res = (d.get("resultList") or {}).get("result") or []
        cache["epmc"] = [{"pmcid": r.get("pmcid"), "isOpenAccess": r.get("isOpenAccess"), "license": r.get("license") or "",
                          "doi": (r.get("doi") or "").lower()} for r in res if (r.get("doi") or "").lower() == doi]
    out = []
    for r in cache["epmc"]:
        if r.get("pmcid") and r.get("isOpenAccess") == "Y":
            out.append(Cand(f"https://europepmc.org/backend/ptpmcrender.fcgi?accid={r['pmcid']}&blobtype=pdf",
                            "pmc", "unknown", r.get("license") or ""))
    return out


def keyed_candidates(http: Http, doi: str) -> list[Cand]:
    out: list[Cand] = []
    if KEYS["CORE_API_KEY"]:
        try:
            d = http.get_json("https://api.core.ac.uk/v3/search/works", params={"q": f'doi:"{doi}"', "limit": 3},
                              headers={"Authorization": f"Bearer {KEYS['CORE_API_KEY']}"}) or {}
            for r in d.get("results") or []:
                if r.get("downloadUrl"):
                    out.append(Cand(r["downloadUrl"], "core"))
        except FetchError:
            pass
    if KEYS["ELSEVIER_API_KEY"] and doi.startswith("10.1016/"):
        out.append(Cand(f"https://api.elsevier.com/content/article/doi/{doi}", "tdm_api", "published",
                        headers={"X-ELS-APIKey": KEYS["ELSEVIER_API_KEY"], "Accept": "application/pdf"}))
    if KEYS["SPRINGER_API_KEY"] and doi.startswith(("10.1007/", "10.1038/", "10.1186/")):
        try:
            d = http.get_json("https://api.springernature.com/openaccess/json",
                              params={"q": f"doi:{doi}", "api_key": KEYS["SPRINGER_API_KEY"]}) or {}
            for r in d.get("records") or []:
                for u in r.get("url") or []:
                    if u.get("format") == "pdf" and u.get("value"):
                        out.append(Cand(u["value"], "tdm_api", "published"))
        except FetchError:
            pass
    return out


_SRC = {"openalex_candidates": "openalex", "s2_candidates": "s2", "epmc_candidates": "epmc"}


def _dedupe(cands: list[Cand]) -> list[Cand]:
    """Dedupe, direct pdf first, then by version rank (stable)."""
    seen, uniq = set(), []
    for c in cands:
        if c.url not in seen:
            seen.add(c.url)
            uniq.append(c)
    uniq.sort(key=lambda c: (c.landing, VERSION_RANK.get(c.version, 3)))
    return uniq


def gather_primary(http: Http, wid: str, row: dict, cache: dict, errs: list[str]) -> list[Cand]:
    """Input columns + OpenAlex OA locations. Source errors are appended to errs as '<source>_<reason>'."""
    cands = input_candidates(row)
    try:
        cands += openalex_candidates(http, wid, row, cache)
    except FetchError as e:
        errs.append(f"openalex_{e.reason}")
    return _dedupe(cands)


def gather_fallback(http: Http, doi: str, cache: dict, errs: list[str], s2_dir: Path | None = None) -> list[Cand]:
    """Semantic Scholar (fallback: only reached when the OpenAlex locations failed), Europe PMC, arXiv, keyed."""
    cands: list[Cand] = []
    if not doi:
        return cands
    arx = ""
    try:
        c, arx = s2_candidates(http, doi, cache, s2_dir)
        cands += c
    except FetchError as e:
        errs.append(f"s2_{e.reason}")
    try:
        cands += epmc_candidates(http, doi, cache)
    except FetchError as e:
        errs.append(f"epmc_{e.reason}")
    if arx:
        cands.append(Cand(f"https://arxiv.org/pdf/{arx}", "arxiv", "submitted"))
    cands += keyed_candidates(http, doi)
    return _dedupe(cands)


def extra_candidates(http: Http, wid: str, doi: str, title: str, cache: dict) -> list[Cand]:
    """Phase 2 legal free-copy sources (tried only if phase 1 produced no valid PDF). Each fails gracefully.
    BASE and OA.mg are skipped: both need registration/keys (see docs/progress/corpus-fetch.md)."""
    if "extra" in cache:
        cache["extra_errors"] = []
        return [Cand(**c) for c in cache["extra"]]
    from lib.fetchlib import norm_text
    from rapidfuzz import fuzz
    out: list[Cand] = []
    errs: list[str] = []

    def safe(name, fn):
        try:
            fn()
        except FetchError as e:
            errs.append(f"{name}:{e.reason}")
        except (KeyError, TypeError, ValueError, AttributeError) as e:
            errs.append(f"{name}:parse_{type(e).__name__}")

    def title_ok(t) -> bool:
        if isinstance(t, list):
            t = t[0] if t else ""
        return fuzz.ratio(norm_text(t or ""), norm_text(title)) >= 90

    def hal():
        if not doi:
            return
        d = http.get_json("https://api.archives-ouvertes.fr/search/", params={
            "q": f'doiId_s:"{doi}"', "fl": "fileMain_s,uri_s,title_s", "wt": "json", "rows": 3}) or {}
        for r in (d.get("response") or {}).get("docs") or []:
            if r.get("fileMain_s"):
                out.append(Cand(r["fileMain_s"], "repository", "unknown"))

    def zenodo():
        for q in ([f'doi:"{doi}"'] if doi else []) + ([f'title:"{title}"'] if title else []):
            d = http.get_json("https://zenodo.org/api/records", params={"q": q, "size": 3}) or {}
            for h in d.get("hits", {}).get("hits") or []:
                md = h.get("metadata") or {}
                if md.get("access_right") != "open" or not title_ok(md.get("title")):
                    continue
                for f in h.get("files") or []:
                    if str(f.get("key", "")).lower().endswith(".pdf"):
                        u = (f.get("links") or {}).get("self")
                        if u:
                            out.append(Cand(u, "repository", "unknown", (md.get("license") or {}).get("id", "")))
            if out:
                return

    def eartharxiv():
        if not title:
            return
        d = http.get_json("https://api.osf.io/v2/preprints/", params={
            "filter[provider]": "eartharxiv", "filter[title]": title[:200], "page[size]": 5}) or {}
        for r in d.get("data") or []:
            if not title_ok((r.get("attributes") or {}).get("title")):
                continue
            pf = (((r.get("relationships") or {}).get("primary_file") or {}).get("data") or {}).get("id")
            if pf:
                out.append(Cand(f"https://osf.io/download/{pf}/", "repository", "submitted"))

    def essoar():
        if not title:
            return
        d = http.get_json("https://api.crossref.org/works", params={
            "query.title": title, "filter": "prefix:10.1002", "rows": 5, "select": "DOI,title"}) or {}
        for r in (d.get("message") or {}).get("items") or []:
            if "essoar" in (r.get("DOI") or "").lower() and title_ok(r.get("title")):
                out.append(Cand(f"https://doi.org/{r['DOI']}", "repository", "submitted", landing=True))

    for name, fn in (("hal", hal), ("zenodo", zenodo), ("eartharxiv", eartharxiv), ("essoar", essoar)):
        safe(name, fn)
    if not any(is_transient(e.split(":", 1)[1]) for e in errs):   # a rate-limited lookup must be retried later
        cache["extra"] = [c.__dict__ for c in out]
    cache["extra_errors"] = errs
    return out


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def try_candidate(http: Http, c: Cand, dest: Path, title: str, depth: int = 0) -> tuple[bool, str, int, str]:
    """Returns (ok, reason, pages, final_url)."""
    tmp = dest.with_suffix(".part")
    try:
        kind, final = http.download(c.url, tmp, headers=c.headers)
    except FetchError as e:
        return False, e.reason, 0, c.url
    if kind == "html":
        body, base = http.last_html
        if depth >= 1:
            return False, "html_no_pdf_link", 0, c.url
        if looks_blocked(body) and not pdf_links_from_html(body, base):
            return False, "html_blocked", 0, c.url
        links = pdf_links_from_html(body, base)
        if not links:
            return False, "html_no_pdf_link", 0, c.url
        last = ("html_no_pdf_link", 0, c.url)
        for l in links[:3]:
            ok, reason, pages, fu = try_candidate(http, Cand(l, c.kind, c.version, c.license), dest, title, depth + 1)
            if ok:
                return ok, reason, pages, fu
            last = (reason, pages, fu)
        return False, last[0], last[1], last[2]
    ok, reason, pages = validate_pdf(tmp, title)
    if ok:
        dest.parent.mkdir(parents=True, exist_ok=True)
        os.replace(tmp, dest)
    else:
        tmp.unlink(missing_ok=True)
    return ok, reason, pages, final


class Manifest:
    def __init__(self, path: Path, paywalled_path: Path):
        self.path, self.pw_path = path, paywalled_path
        self.lock = threading.Lock()

    def _append(self, path: Path, cols: list[str], row: dict) -> None:
        new = not path.exists() or path.stat().st_size == 0
        with self.lock, open(path, "a", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
            if new:
                w.writeheader()
            w.writerow(row)

    def add(self, row: dict) -> None:
        self._append(self.path, MANIFEST_COLS, row)

    def latest(self) -> dict[str, dict]:
        if not self.path.exists():
            return {}
        with open(self.path, newline="", encoding="utf-8") as f:
            return {r["openalex_id"]: r for r in csv.DictReader(f)}

    def add_paywalled(self, row: dict) -> None:
        self._append(self.pw_path, PW_COLS, row)

    def remove_paywalled(self, ids) -> None:
        """Drop ids from paywalled_request_list.csv and paywalled_dois.txt (rows being re-attempted)."""
        ids = set(ids)
        with self.lock:
            if not self.pw_path.exists():
                return
            with open(self.pw_path, newline="", encoding="utf-8") as f:
                rows = {r["openalex_id"]: r for r in csv.DictReader(f) if r["openalex_id"] not in ids}
            self._write_pw(rows)

    def _write_pw(self, rows: dict) -> None:
        import io
        buf = io.StringIO()
        w = csv.DictWriter(buf, fieldnames=PW_COLS, extrasaction="ignore")
        w.writeheader()
        for k in sorted(rows):
            w.writerow(rows[k])
        atomic_write(self.pw_path, buf.getvalue())

        def sc(r):
            try:
                v = -float(r.get("total") or "nan")
                return v if v == v else 0.0
            except ValueError:
                return 0.0

        ranked = sorted(rows.values(), key=lambda r: (sc(r), r["openalex_id"]))
        atomic_write(self.pw_path.with_name("paywalled_dois.txt"), "".join(r["doi"] + "\n" for r in ranked if r["doi"]))

    def compact(self) -> None:
        """Last row per id wins; sorted by id; paywalled list rebuilt from the same rows (dedup)."""
        with self.lock:
            lat = self.latest()
            if lat:
                import io
                buf = io.StringIO()
                w = csv.DictWriter(buf, fieldnames=MANIFEST_COLS, extrasaction="ignore")
                w.writeheader()
                for k in sorted(lat):
                    w.writerow(lat[k])
                atomic_write(self.path, buf.getvalue())
            if self.pw_path.exists():
                with open(self.pw_path, newline="", encoding="utf-8") as f:
                    rows = {r["openalex_id"]: r for r in csv.DictReader(f)}
                self._write_pw({k: v for k, v in rows.items() if lat.get(k, {}).get("status") == "paywalled"})


def _rel(p: Path) -> str:
    try:
        return str(p.relative_to(paths.ROOT))
    except ValueError:
        return str(p)


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def manual_hint(title: str) -> str:
    from urllib.parse import quote_plus
    q = quote_plus(title)
    return f"https://scholar.google.com/scholar?q={q} | https://www.researchgate.net/search/publication?q={q}"


TRANSIENT_ROW_RE = re.compile(r"http_(429|503|5\d\d)|timeout|net_")


def is_transient_row(r: dict) -> bool:
    """Manifest row that --retry-transient should re-attempt: reason starts with 'transient:', failed with an
    http_5xx/timeout/net_ reason, or (legacy bug) recorded paywalled/failed with an http_429/503 in the reason."""
    reason = r.get("failure_reason") or ""
    st = r.get("status")
    if st == "ok" or not reason:
        return False
    if reason.startswith("transient:"):
        return True
    if re.search(r"http_(429|503)", reason):
        return True
    return st == "failed" and bool(TRANSIENT_ROW_RE.search(reason))


def process_paper(http: Http, man: Manifest, row: dict, pdf_root: Path, cache_dir: Path,
                  retry_failed: bool = False, s2_dir: Path | None = None) -> dict:
    wid, doi = norm_id(row["openalex_id"]), norm_doi(row.get("doi"))
    title = str(row.get("title") or "")
    bucket = str(row.get("primary_bucket") or "").strip()
    bucket = bucket if bucket and bucket.lower() not in ("nan", "none") else "unsorted"
    dest = pdf_root / bucket / f"{wid}.pdf"
    cpath = cache_dir / f"{wid}.json"
    s2_dir = s2_dir if s2_dir is not None else cache_dir.parent / "s2"
    cache = load_json(cpath, {})
    if retry_failed:
        for k in ("failed", "openalex", "s2", "epmc", "extra"):
            cache.pop(k, None)
        sp = s2_path(s2_dir, doi) if doi else None
        if sp is not None:
            sp.unlink(missing_ok=True)
    failed: dict[str, str] = cache.setdefault("failed", {})
    for u in [u for u, r in failed.items() if is_transient(r)]:   # old caches may hold rate-limit results as dead
        del failed[u]
    out = {"openalex_id": wid, "doi": doi, "title": title, "primary_bucket": bucket, "status": "failed",
           "pdf_path": "", "sha256": "", "bytes": "", "pages": "", "source_url": "", "source_kind": "",
           "version": "", "license": "", "fetched_at": now(), "failure_reason": ""}
    reasons: list[str] = []      # definitive candidate failures
    transient: list[str] = []    # transient failures (source lookups and candidate downloads)
    errs: list[str] = []         # definitive source-lookup errors
    tried: set[str] = set()
    won = False

    def note_err(es: list[str]) -> None:
        for e in es:
            r = e.split("_", 1)[1] if e.split("_", 1)[0] in ("openalex", "s2", "epmc") else e
            (transient if is_transient(r) else errs).append(e)

    def attempt(cands: list[Cand]) -> bool:
        for c in cands:
            if c.url in tried:
                continue
            tried.add(c.url)
            if c.url in failed:
                reasons.append(failed[c.url])
                continue
            ok, reason, pages, final = try_candidate(http, c, dest, title)
            if ok:
                out.update(status="ok", pdf_path=_rel(dest), sha256=sha256_file(dest),
                           bytes=dest.stat().st_size, pages=pages, source_url=final, source_kind=c.kind,
                           version=c.version, license=c.license, failure_reason="")
                return True
            if is_transient(reason):
                transient.append(f"{c.kind}_{reason}")      # never cached as dead
            else:
                failed[c.url] = reason
                reasons.append(reason)
                atomic_write(cpath, json.dumps(cache, indent=1))
        return False

    es: list[str] = []
    won = attempt(gather_primary(http, wid, row, cache, es))
    note_err(es)
    if not won:                      # Semantic Scholar etc. only when the OpenAlex/input locations failed
        es = []
        won = attempt(gather_fallback(http, doi, cache, es, s2_dir))
        note_err(es)
    if not won:
        extra = extra_candidates(http, wid, doi, title, cache)
        for e in cache.get("extra_errors", []):
            name, r = e.split(":", 1)
            (transient if is_transient(r) else errs).append(f"{name}_{r}")
        won = attempt(extra)
    if not won:
        parts = []
        if transient:
            parts.append("transient:" + ",".join(dict.fromkeys(transient)))
        parts += sorted(set(reasons))
        if parts:
            out["failure_reason"] = ";".join(parts)
        else:
            out["failure_reason"] = "no_source" + ("".join(";" + e for e in dict.fromkeys(errs)))
        if transient:
            out["status"] = "failed"
        elif not reasons or all(r in BLOCKING for r in reasons):
            out["status"] = "paywalled"
    atomic_write(cpath, json.dumps(cache, indent=1))
    man.add(out)
    if out["status"] == "paywalled":
        man.add_paywalled({"openalex_id": wid, "doi": doi, "title": title, "venue": row.get("venue_name") or "",
                           "publisher": row.get("publisher") or "", "total": row.get("total") or "",
                           "doi_url": f"https://doi.org/{doi}" if doi else "",
                           "manual_lookup_hint": manual_hint(title)})
    return out
