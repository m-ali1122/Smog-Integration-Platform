#!/usr/bin/env python
"""Stage 1 of news/CONTRACT.md: raw Express Tribune CSVs -> news/articles.parquet.

Rebuilds from scratch every run (deterministic: files sorted by date, then section name).
Side outputs under news/: ingest_report.json, bad_files.csv, bad_rows.csv, dedup_log.csv.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import re
import sys
import time
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lib.paths import NAAAS_NEWS, NEWS  # noqa: E402

EXPECTED_COLS = ["Unnamed: 0", "Header", "Summary", "Detail", "Link", "Category", "CreationDate", "Pic_url"]
OUTLET = "express_tribune"
MIN_BODY_DUP_LEN = 50  # bodies shorter than this are not treated as duplicates of each other
ENCODINGS = ["utf-8", "utf-8-sig", "cp1252", "latin-1"]

# trailing boilerplate: "Published in The Express Tribune, March 3rd, 2024." then optional "Like ... Facebook..." lines
_PUB_RE = re.compile(r"\n?[ \t]*Published in The Express Tribune,[^\n]*\n?(?:[ \t]*Like [^\n]*\n?)*\s*\Z", re.I)
_LIKE_RE = re.compile(r"(?:\n[ \t]*Like [^\n]*(?:Facebook|Twitter)[^\n]*)+\s*\Z", re.I)
_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}")

csv.field_size_limit(sys.maxsize)


def canonical_url(url: str) -> str:
    """Lowercase host, https scheme, drop query/fragment/trailing slash."""
    u = urlsplit(url.strip())
    host = (u.hostname or "").lower()
    if host.startswith("www."):
        host = host[4:]
    path = u.path.rstrip("/")
    return f"https://{host}{path}"


def article_id(url: str) -> str:
    return hashlib.sha1(canonical_url(url).encode("utf-8")).hexdigest()


def strip_boilerplate(body: str) -> str:
    out = _PUB_RE.sub("", body)
    if out == body:
        out = _LIKE_RE.sub("", body)
    return out.rstrip()


def parse_date(value: str | None) -> str | None:
    if not value:
        return None
    m = _DATE_RE.match(value.strip())
    if not m:
        return None
    try:
        return pd.Timestamp(m.group(0)).strftime("%Y-%m-%d")
    except (ValueError, TypeError):
        return None


def decode(raw: bytes) -> tuple[str, str]:
    for enc in ENCODINGS:
        try:
            return raw.decode(enc), enc
        except UnicodeDecodeError:
            continue
    raise AssertionError("latin-1 cannot fail")


def parse_csv_text(text: str) -> tuple[list[dict], list[tuple[int, str]]]:
    """Return (good rows with 'source_row', bad rows [(row_index, reason)]). Raises ValueError on a bad header."""
    reader = csv.reader(io.StringIO(text, newline=""))
    try:
        header = next(reader)
    except StopIteration:
        raise ValueError("empty file")
    header = [h.lstrip("﻿") for h in header]
    if header not in (EXPECTED_COLS, EXPECTED_COLS[:-1]):  # 7-col variant (no Pic_url) exists from 2025-04-26
        raise ValueError(f"unexpected header {header!r}")
    ncol = len(header)
    good, bad, i = [], [], -1
    while True:
        try:
            rec = next(reader)
        except StopIteration:
            break
        except csv.Error as e:
            bad.append((i + 1, f"csv.Error: {e}"))
            i += 1
            break  # reader state is unreliable after a csv.Error
        i += 1
        if not rec:
            bad.append((i, "blank line"))
        elif len(rec) != ncol:
            bad.append((i, f"{len(rec)} fields, expected {ncol}"))
        else:
            d = dict(zip(header, rec))
            if not d["Link"].strip():
                bad.append((i, "missing Link"))
            else:
                d["source_row"] = i
                good.append(d)
    return good, bad


def build(root: Path, out_dir: Path) -> dict:
    t0 = time.time()
    files = sorted(root.glob("*/*/*.csv"), key=lambda p: (p.parent.name, p.name))
    stats: Counter = Counter()
    bad_files: list[dict] = []
    bad_rows: list[dict] = []
    dedup_log: list[dict] = []
    by_id: dict[str, dict] = {}
    body_seen: dict[str, str] = {}  # body_sha1 -> article_id kept
    enc_counter: Counter = Counter()

    for f in files:
        rel = str(f.relative_to(root))
        stats["files_total"] += 1
        raw = f.read_bytes()
        if not raw.strip():
            bad_files.append({"file": rel, "reason": "empty file"})
            continue
        text, enc = decode(raw)
        enc_counter[enc] += 1
        try:
            good, bad = parse_csv_text(text)
        except ValueError as e:
            bad_files.append({"file": rel, "reason": str(e)})
            continue
        for ri, reason in bad:
            bad_rows.append({"file": rel, "row": ri, "reason": reason})
        stats["files_ok"] += 1
        stats["rows_good"] += len(good)
        stats["rows_bad"] += len(bad)
        folder_date = f.parent.name
        section = f.stem
        for d in good:
            aid = article_id(d["Link"])
            if aid in by_id:
                rec = by_id[aid]
                if section not in rec["sections"]:
                    rec["sections"].append(section)
                stats["dup_url_dropped"] += 1
                dedup_log.append({"kind": "url", "dropped_file": rel, "dropped_row": d["source_row"], "kept_article_id": aid})
                continue
            body = d["Detail"]
            bsha = hashlib.sha1(body.encode("utf-8")).hexdigest()
            if len(body.strip()) >= MIN_BODY_DUP_LEN and bsha in body_seen:
                kept = body_seen[bsha]
                if section not in by_id[kept]["sections"]:
                    by_id[kept]["sections"].append(section)
                stats["dup_body_dropped"] += 1
                dedup_log.append({"kind": "body", "dropped_file": rel, "dropped_row": d["source_row"], "kept_article_id": kept})
                continue
            pd_ = parse_date(d["CreationDate"])
            by_id[aid] = {
                "article_id": aid,
                "outlet": OUTLET,
                "url": canonical_url(d["Link"]),
                "section": section,
                "sections": [section],
                "published_date": pd_ or folder_date,
                "date_source": "CreationDate" if pd_ else "folder",
                "title": d["Header"],
                "summary": d["Summary"],
                "body": body,
                "body_clean": strip_boilerplate(body),
                "body_sha1": bsha,
                "source_file": rel,
                "source_row": d["source_row"],
                "_folder_date": folder_date,
            }
            if len(body.strip()) >= MIN_BODY_DUP_LEN:
                body_seen[bsha] = aid

    df = pd.DataFrame(list(by_id.values()))
    df["sections"] = df["sections"].map(sorted)
    df = df.sort_values(["published_date", "article_id"]).reset_index(drop=True)
    stats["date_mismatch_vs_folder"] = int((df["published_date"] != df["_folder_date"]).sum())
    df = df.drop(columns="_folder_date")
    out_dir.mkdir(parents=True, exist_ok=True)
    df.to_parquet(out_dir / "articles.parquet", index=False)
    pd.DataFrame(bad_files, columns=["file", "reason"]).to_csv(out_dir / "bad_files.csv", index=False)
    pd.DataFrame(bad_rows, columns=["file", "row", "reason"]).to_csv(out_dir / "bad_rows.csv", index=False)
    pd.DataFrame(dedup_log, columns=["kind", "dropped_file", "dropped_row", "kept_article_id"]).to_csv(
        out_dir / "dedup_log.csv", index=False)
    stats.update({"files_bad": len(bad_files), "articles_out": len(df)})
    report = {**stats, "encodings": dict(enc_counter), "runtime_s": round(time.time() - t0, 1),
              "pandas": pd.__version__}
    (out_dir / "ingest_report.json").write_text(json.dumps(report, indent=2, sort_keys=True))
    return report


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", type=Path, default=NAAAS_NEWS)
    ap.add_argument("--out", type=Path, default=NEWS)
    a = ap.parse_args()
    print(json.dumps(build(a.root, a.out), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
