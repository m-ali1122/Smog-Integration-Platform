#!/usr/bin/env python
"""Import PDFs a human obtained via library access: corpus/inbox/*.pdf -> corpus/pdfs/<bucket>/<id>.pdf."""
from __future__ import annotations

import argparse
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd
import pymupdf
from rapidfuzz import fuzz, process

from lib import paths
from lib.fetchlib import norm_doi, norm_text, validate_pdf
from lib.fetcher import Manifest, now, sha256_file

DOI_RE = re.compile(r"\b(10\.\d{4,9}/[^\s\"<>]+)", re.I)


def first_pages_text(pdf: Path, n: int = 2) -> str:
    with pymupdf.open(pdf) as d:
        return " ".join(d[i].get_text() for i in range(min(n, d.page_count)))


def match(text: str, cands: pd.DataFrame, titles: list[str], thr: float = 0.85) -> tuple[dict | None, str]:
    """Return (candidate row, how) or (None, reason)."""
    by_doi = {norm_doi(d): i for i, d in enumerate(cands["doi"]) if isinstance(d, str) and d}
    for m in DOI_RE.findall(text):
        d = norm_doi(m).rstrip(".,;)")
        for dd in (d, d.rstrip(".")):
            if dd in by_doi:
                return cands.iloc[by_doi[dd]].to_dict(), "doi"
    nt = norm_text(text)
    hits = process.extract(nt, titles, scorer=fuzz.partial_ratio, limit=3, score_cutoff=thr * 100)
    hits = [h for h in hits if len(h[0]) >= 20]
    if not hits:
        return None, "no_doi_no_title_match"
    if len(hits) > 1 and hits[0][1] - hits[1][1] < 3:
        return None, "ambiguous_title_match"
    return cands.iloc[hits[0][2]].to_dict(), "title"


def import_one(pdf: Path, cands, titles, man: Manifest, pdf_root: Path) -> tuple[bool, str]:
    try:
        text = first_pages_text(pdf)
    except Exception as e:
        return False, f"unreadable:{type(e).__name__}"
    row, how = match(text, cands, titles)
    if row is None:
        return False, how
    wid = str(row["openalex_id"]).split("/")[-1]
    ok, reason, pages = validate_pdf(pdf, str(row["title"]))
    if not ok:
        return False, f"validation_failed:{reason}(matched {wid} by {how})"
    bucket = str(row.get("primary_bucket") or "").strip()
    bucket = bucket if bucket and bucket.lower() not in ("nan", "none") else "unsorted"
    dest = pdf_root / bucket / f"{wid}.pdf"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(pdf), dest)
    man.add({"openalex_id": wid, "doi": norm_doi(row.get("doi")), "title": row["title"], "primary_bucket": bucket,
             "status": "ok", "pdf_path": str(dest.relative_to(paths.ROOT)), "sha256": sha256_file(dest),
             "bytes": dest.stat().st_size, "pages": pages, "source_url": "", "source_kind": "manual_import",
             "version": "unknown", "license": "", "fetched_at": now(), "failure_reason": ""})
    return True, f"{wid} by {how}"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--inbox", type=Path, default=paths.CORPUS / "inbox")
    ap.add_argument("--candidates", type=Path, default=paths.CORPUS / "candidates.parquet")
    ap.add_argument("--corpus", type=Path, default=paths.CORPUS)
    ap.add_argument("--pdf-root", type=Path, default=paths.CORPUS_PDFS)
    a = ap.parse_args()
    a.inbox.mkdir(parents=True, exist_ok=True)
    cands = pd.read_parquet(a.candidates, columns=["openalex_id", "doi", "title", "primary_bucket"])
    titles = [norm_text(t) for t in cands["title"].fillna("")]
    man = Manifest(a.corpus / "manifest.csv", a.corpus / "paywalled_request_list.csv")
    un = a.inbox / "unmatched"
    un.mkdir(exist_ok=True)
    n_ok = n_bad = 0
    for pdf in sorted(a.inbox.glob("*.pdf")):
        ok, msg = import_one(pdf, cands, titles, man, a.pdf_root)
        print(("OK   " if ok else "FAIL ") + pdf.name + " -> " + msg)
        if ok:
            n_ok += 1
        else:
            n_bad += 1
            shutil.move(str(pdf), un / pdf.name)
            with open(un / "reasons.log", "a", encoding="utf-8") as f:
                f.write(f"{now()}\t{pdf.name}\t{msg}\n")
    man.compact()
    print(f"imported={n_ok} unmatched={n_bad}")


if __name__ == "__main__":
    main()
