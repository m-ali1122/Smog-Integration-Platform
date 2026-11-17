#!/usr/bin/env python
"""Per ok PDF in manifest.csv -> corpus/text/<openalex_id>.jsonl (one JSON per page: page, text, ctrl_chars)."""
from __future__ import annotations

import argparse
import csv
import json
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pymupdf

from lib import paths

KEEP_WS = {"\n", "\t"}
# Zero-width / invisible format chars that corrupt matching; U+2212 (minus) and U+2013 (en dash) are NOT in this set.
INVISIBLE = {0x00AD, 0x200B, 0x200C, 0x200D, 0x200E, 0x200F, 0x2060, 0xFEFF, 0x202A, 0x202B, 0x202C, 0x202D, 0x202E}


def clean(text: str) -> tuple[str, int]:
    out, n = [], 0
    for ch in text:
        if ch == "\r":
            out.append("\n")
        elif ch in KEEP_WS:
            out.append(ch)
        elif unicodedata.category(ch) == "Cc" or ord(ch) in INVISIBLE or ch == "￾":
            n += 1
        else:
            out.append(ch)
    return "".join(out), n


def extract(pdf: Path, dest: Path) -> tuple[int, int]:
    pages, ctrl = 0, 0
    tmp = dest.with_suffix(".jsonl.tmp")
    with pymupdf.open(pdf) as doc, open(tmp, "w", encoding="utf-8") as f:
        for i, pg in enumerate(doc, 1):
            t, n = clean(pg.get_text())
            f.write(json.dumps({"page": i, "text": t, "ctrl_chars": n}, ensure_ascii=False) + "\n")
            pages += 1
            ctrl += n
    tmp.replace(dest)
    return pages, ctrl


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--manifest", type=Path, default=paths.CORPUS / "manifest.csv")
    ap.add_argument("--out", type=Path, default=paths.CORPUS_TEXT)
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    done = skipped = failed = ctrl_total = 0
    with open(a.manifest, newline="", encoding="utf-8") as f:
        rows = [r for r in csv.DictReader(f) if r["status"] == "ok"]
    for r in rows:
        pdf = paths.ROOT / r["pdf_path"]
        dest = a.out / f"{r['openalex_id']}.jsonl"
        if dest.exists() and not a.force:
            skipped += 1
            continue
        try:
            _, c = extract(pdf, dest)
            done += 1
            ctrl_total += c
        except Exception as e:
            failed += 1
            print(f"FAIL {r['openalex_id']}: {type(e).__name__}: {e}", file=sys.stderr)
    print(f"extracted={done} skipped={skipped} failed={failed} control_chars_stripped={ctrl_total}")


if __name__ == "__main__":
    main()
