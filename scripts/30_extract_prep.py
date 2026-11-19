#!/usr/bin/env python3
"""Prepare compact, page-numbered text inputs for claim extraction.

Reads corpus/text/<id>.jsonl (one JSON per page: page, text), strips the reference list where a
heading is detectable (page numbers of kept text are preserved), writes extraction/pilot/input/<id>.txt.
Idempotent: re-running overwrites with identical output.
"""
from __future__ import annotations
import argparse, csv, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TEXT = ROOT / "corpus" / "text"
OUT = ROOT / "extraction" / "pilot" / "input"
REF_RE = re.compile(r"^\s*(?:\d+\.?\s*)?(references?(?: and notes)?|bibliography|literature cited|works cited)\s*$", re.I | re.M)


def load_pages(oid: str) -> list[dict]:
    p = TEXT / f"{oid}.jsonl"
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]


def strip_refs(pages: list[dict]) -> tuple[list[dict], int | None]:
    """Cut from the last 'References' heading that sits in the back half of the paper. Returns (pages, cut_page)."""
    n = len(pages)
    cut = None
    for i, pg in enumerate(pages):
        if i < n * 0.4:
            continue
        for m in REF_RE.finditer(pg["text"]):
            cut = (i, m.start())
            break
        if cut:
            break
    if not cut:
        return pages, None
    i, off = cut
    out = pages[:i] + [{"page": pages[i]["page"], "text": pages[i]["text"][:off]}]
    return out, pages[i]["page"]


def prep(oid: str) -> dict:
    pages = load_pages(oid)
    kept, cut = strip_refs(pages)
    parts = [f"=== PAGE {p['page']} ===\n{p['text'].strip()}\n" for p in kept if p["text"].strip()]
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{oid}.txt").write_text("\n".join(parts), encoding="utf-8")
    return {"id": oid, "pages": len(pages), "kept": len(kept), "refs_cut_page": cut,
            "chars": sum(len(p) for p in parts)}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("ids", nargs="*", help="openalex ids (default: extraction/pilot/pilot_ids.csv)")
    ap.add_argument("--csv", default=str(ROOT / "extraction/pilot/pilot_ids.csv"))
    a = ap.parse_args()
    ids = a.ids or [r["openalex_id"] for r in csv.DictReader(open(a.csv, encoding="utf-8"))]
    fail = 0
    for oid in ids:
        if not (TEXT / f"{oid}.jsonl").exists():
            print(f"FAIL {oid}: no text file"); fail += 1; continue
        print(prep(oid))
    return 1 if fail else 0


if __name__ == "__main__":
    sys.exit(main())
