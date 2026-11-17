"""Helpers for legal PDF acquisition (corpus/CONTRACT.md). No shadow libraries, no emails sent anywhere."""
from __future__ import annotations

import html as htmllib
import json
import os
import re
import threading
import time
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urljoin, urlparse

import httpx
import pymupdf
from rapidfuzz import fuzz

from lib.paths import USER_AGENT

MAX_BYTES = 60 * 1024 * 1024
MIN_PAGES = 3
TITLE_THRESHOLD = 0.8
VERSION_RANK = {"published": 0, "accepted": 1, "submitted": 2, "unknown": 3}
MANIFEST_COLS = ["openalex_id", "doi", "title", "primary_bucket", "status", "pdf_path", "sha256", "bytes",
                 "pages", "source_url", "source_kind", "version", "license", "fetched_at", "failure_reason"]


# ---------------------------------------------------------------- rate limiting / http
class HostLimiter:
    """Minimum interval between requests per host (thread-safe, shared by all workers). penalize() pushes the
    whole host back (used after a 429/503) so every worker waits, not just the one that was throttled."""

    def __init__(self, default: float = 1.0, per_host: dict[str, float] | None = None):
        self.default, self.per_host = default, per_host or {}
        self._next: dict[str, float] = {}
        self._lock = threading.Lock()

    def wait(self, host: str) -> None:
        gap = self.per_host.get(host, self.default)
        with self._lock:
            now = time.monotonic()
            t = max(now, self._next.get(host, 0.0))
            self._next[host] = t + gap
        if t > now:
            time.sleep(t - now)

    def penalize(self, host: str, seconds: float) -> None:
        with self._lock:
            self._next[host] = max(self._next.get(host, 0.0), time.monotonic() + seconds)


MAX_BACKOFF = 60.0
TRIES = 3


def is_transient(reason: str) -> bool:
    """Rate limits, server errors, timeouts and connection errors say nothing about whether a paper is open."""
    r = reason or ""
    return r in ("http_429", "http_503", "timeout") or r.startswith(("http_5", "net_"))


def _retry_after(r: httpx.Response) -> float | None:
    v = r.headers.get("Retry-After")
    try:
        return max(0.0, float(v)) if v else None
    except ValueError:
        return None  # HTTP-date form: fall back to exponential backoff


class FetchError(Exception):
    def __init__(self, reason: str, retry_after: float | None = None):
        super().__init__(reason)
        self.reason, self.retry_after = reason, retry_after

    @property
    def transient(self) -> bool:
        return is_transient(self.reason)


@dataclass
class Http:
    limiter: HostLimiter = field(default_factory=lambda: HostLimiter(
        1.0, {"api.semanticscholar.org": 1.1, "api.openalex.org": 0.2, "www.ebi.ac.uk": 0.3,
              "export.arxiv.org": 3.0, "arxiv.org": 3.0}))
    timeout: float = 45.0
    client: httpx.Client = field(default_factory=lambda: httpx.Client(
        headers={"User-Agent": USER_AGENT}, follow_redirects=True, timeout=45.0))

    def _backoff(self, host: str, e: FetchError, i: int) -> None:
        """Penalise the host for everyone, honouring Retry-After, capped at MAX_BACKOFF."""
        delay = min(MAX_BACKOFF, e.retry_after if e.retry_after is not None else 3 * 2 ** i)
        self.limiter.penalize(host, delay)

    def _json(self, method: str, url: str, params=None, headers=None, body=None, tries: int = TRIES):
        host = urlparse(url).netloc
        err = FetchError("http_429")
        for i in range(tries):
            self.limiter.wait(host)
            try:
                r = self.client.request(method, url, params=params, headers=headers, json=body)
            except httpx.HTTPError as e:
                err = FetchError("timeout" if isinstance(e, httpx.TimeoutException) else f"net_{type(e).__name__}")
                if i < tries - 1:
                    self._backoff(host, err, i)
                continue
            if r.status_code in (429, 503):
                err = FetchError(f"http_{r.status_code}", _retry_after(r))
                if i < tries - 1:
                    self._backoff(host, err, i)
                continue
            if r.status_code == 404:
                return None
            if r.status_code >= 400:
                raise FetchError(f"http_{r.status_code}")
            try:
                return r.json()
            except ValueError:
                raise FetchError("bad_json")
        raise err

    def get_json(self, url: str, params=None, headers=None, tries: int = TRIES):
        return self._json("GET", url, params, headers, None, tries)

    def post_json(self, url: str, body, params=None, headers=None, tries: int = TRIES):
        return self._json("POST", url, params, headers, body, tries)

    def download(self, url: str, dest: Path, headers=None, tries: int = TRIES) -> tuple[str, str]:
        """Download with retry on transient failures (429/503 honour Retry-After, timeouts, connection errors)."""
        host = urlparse(url).netloc
        for i in range(tries):
            try:
                return self._download_once(url, dest, headers)
            except FetchError as e:
                if not e.transient or i == tries - 1:
                    raise
                self._backoff(host, e, i)
        raise FetchError("timeout")  # unreachable

    def _download_once(self, url: str, dest: Path, headers=None) -> tuple[str, str]:
        """Stream url to dest (capped). Returns (kind, final_url): kind 'pdf' (file at dest) or 'html' (text
        returned via dest.with_suffix('.html') is NOT written; html body stored in self.last_html)."""
        host = urlparse(url).netloc
        self.limiter.wait(host)
        h = {"Accept": "application/pdf,text/html;q=0.8,*/*;q=0.5"}
        h.update(headers or {})
        try:
            with self.client.stream("GET", url, headers=h) as r:
                if r.status_code >= 400:
                    raise FetchError(f"http_{r.status_code}", _retry_after(r))
                total, first, buf = 0, True, bytearray()
                is_pdf = False
                f = None
                try:
                    for chunk in r.iter_bytes(65536):
                        if first:
                            first = False
                            is_pdf = chunk.lstrip()[:5].startswith(b"%PDF")
                            if is_pdf:
                                dest.parent.mkdir(parents=True, exist_ok=True)
                                f = open(dest, "wb")
                        total += len(chunk)
                        if total > MAX_BYTES and is_pdf:
                            raise FetchError("too_large")
                        if is_pdf:
                            f.write(chunk)
                        else:
                            buf += chunk
                            if len(buf) > 3_000_000:
                                break
                finally:
                    if f:
                        f.close()
                if is_pdf:
                    return "pdf", str(r.url)
                self.last_html = (bytes(buf).decode(r.encoding or "utf-8", "replace"), str(r.url))
                return "html", str(r.url)
        except FetchError:
            dest.unlink(missing_ok=True)
            raise
        except httpx.HTTPError as e:
            dest.unlink(missing_ok=True)
            raise FetchError("timeout" if isinstance(e, httpx.TimeoutException) else f"net_{type(e).__name__}")


# ---------------------------------------------------------------- validation
def norm_text(s: str) -> str:
    s = unicodedata.normalize("NFKD", s or "")
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = s.lower().replace("ﬁ", "fi").replace("ﬂ", "fl")
    s = re.sub(r"<[^>]+>", " ", s)
    s = re.sub(r"[^\w\s]|_", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def title_score(title: str, page_text: str) -> float:
    t, p = norm_text(title), norm_text(page_text)
    if not t:
        return 0.0
    words = t.split()
    pw = set(p.split())
    cover = sum(w in pw for w in words) / len(words)
    part = fuzz.partial_ratio(t, p) / 100 if len(p) >= 1 else 0.0
    return max(cover, part)


_SI_HEAD = re.compile(r"^\W*(?:online\s+)?(?:electronic\s+)?(?:supplement(?:ary|al)|supporting)\s+"
                      r"(?:information|materials?|data|text|methods)\b", re.I)
_SI_LABEL = re.compile(r"(?:^|\n)\s*(?:page\s+)?S[-\u2010-\u2015 ]?1\s*(?:\n|$)|\bpage\s+S[-\u2010-\u2015 ]?1\b", re.I)
_MAIN_REF = re.compile(r"\b(?:fig(?:ure)?s?|tables?)\.?\s*\(?(\d+)\b", re.I)
SI_MAX_MAIN_REFS = 3


def is_supplement_only(page_texts: list[str]) -> bool:
    """True when page 1 is labelled S1 or opens with a 'Supplementary/Supporting Information' heading AND the
    document has (almost) no main-text Figure/Table N references (SI items are numbered S1, S2...)."""
    if not page_texts:
        return False
    first = page_texts[0] or ""
    lines = [l.strip() for l in first.splitlines() if l.strip()][:12]
    head = any(_SI_HEAD.match(l) for l in lines) or bool(_SI_LABEL.search(first))
    if not head:
        return False
    return len(_MAIN_REF.findall("\n".join(page_texts))) <= SI_MAX_MAIN_REFS


def validate_pdf(path: Path, title: str) -> tuple[bool, str, int]:
    """Contract check. Returns (ok, reason, pages); reason is 'ok' when ok."""
    try:
        with open(path, "rb") as f:
            head = f.read(1024)
    except OSError:
        return False, "unreadable", 0
    if b"%PDF" not in head[:1024].lstrip()[:8]:
        return False, "not_pdf_magic", 0
    try:
        doc = pymupdf.open(path)
    except Exception:
        return False, "pdf_corrupt", 0
    try:
        n = doc.page_count
        if n < MIN_PAGES:
            return False, f"too_few_pages({n})", n
        text = ""
        for i in range(min(2, n)):
            text += " " + doc[i].get_text()
        alltext = text
        if len(text.strip()) < 50:
            for i in range(2, min(n, 6)):
                alltext += doc[i].get_text()
            if len(alltext.strip()) < 50:
                return False, "no_text", n
        if title_score(title, text) < TITLE_THRESHOLD:
            return False, "title_mismatch", n
        if is_supplement_only([doc[i].get_text() for i in range(n)]):
            return False, "supplement_only", n
        return True, "ok", n
    except Exception as e:
        return False, f"pdf_error_{type(e).__name__}", 0
    finally:
        doc.close()


# ---------------------------------------------------------------- HTML landing page -> pdf url
_META = re.compile(r'<meta[^>]+name=["\']citation_pdf_url["\'][^>]*>', re.I)
_CONTENT = re.compile(r'content=["\']([^"\']+)["\']', re.I)
_HREF = re.compile(r'href=["\']([^"\']+)["\']', re.I)


def pdf_links_from_html(body: str, base_url: str) -> list[str]:
    """Return candidate PDF URLs found on an OA landing page (no login/captcha bypass)."""
    out: list[str] = []
    for m in _META.finditer(body):
        c = _CONTENT.search(m.group(0))
        if c:
            out.append(urljoin(base_url, htmllib.unescape(c.group(1))))
    host = urlparse(base_url).netloc
    for m in _HREF.finditer(body):
        h = htmllib.unescape(m.group(1))
        low = h.lower()
        if "pdfft" in low or low.split("?")[0].endswith(".pdf") or (
                ("mdpi.com" in host and low.rstrip("/").endswith("/pdf")) or
                ("copernicus.org" in host and low.endswith(".pdf")) or
                ("link.springer.com" in host and "/content/pdf/" in low)):
            out.append(urljoin(base_url, h))
    seen, res = set(), []
    for u in out:
        if u != base_url and u not in seen and not u.lower().startswith("javascript"):
            seen.add(u)
            res.append(u)
    return res


def looks_blocked(body: str) -> bool:
    b = body[:20000].lower()
    return any(k in b for k in ("captcha", "are you a robot", "sign in to", "purchase pdf", "access denied", "cloudflare"))


# ---------------------------------------------------------------- misc
def norm_id(x: str) -> str:
    return str(x).rstrip("/").split("/")[-1]


def norm_doi(d) -> str:
    d = str(d or "").strip().lower()
    return re.sub(r"^https?://(dx\.)?doi\.org/", "", d) if d not in ("nan", "none") else ""


def normalize_version(v) -> str:
    v = (v or "").lower()
    if v in ("publishedversion", "published"):
        return "published"
    if v in ("acceptedversion", "accepted"):
        return "accepted"
    if v in ("submittedversion", "submitted"):
        return "submitted"
    return "unknown"


def atomic_write(path: Path, text: str) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def load_json(path: Path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default
