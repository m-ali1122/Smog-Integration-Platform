#!/usr/bin/env python3
"""Validate extraction/papers/*.json (schema, enums, verbatim quotes, magnitudes, dataset ids, ECO IRIs).

Method reused from the dengue KG validator (page-windowed verbatim search), but normalisation is STRICTER on
minus signs: dashes are unified to '-' and kept; only line-break hyphenation is tolerated (both readings
tried); a quote that starts with a digit does not match text whose digit is preceded by a sign minus.
Manuscript margin line numbers (lines that are only an integer) are removed from page and quote.
Exit code 1 if any claim/dataset fails. Report: extraction/check_report.md
"""
from __future__ import annotations
import argparse, csv, json, re, sys, unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEXT = ROOT / "corpus" / "text"
TERM_MAP = ROOT / "ontology" / "term_map.csv"
PAPERS = ROOT / "extraction" / "papers"
REPORT = ROOT / "extraction" / "check_report.md"

KINDS = {"met_variable", "emission_source", "event", "pollutant", "circulation", "other"}
DIRECTIONS = {"increases", "decreases", "no_effect", "nonlinear", "mixed", "associated"}
METRICS = {"r", "beta", "percent", "elasticity", "other"}
DESIGNS = {"observational_timeseries", "statistical_model", "causal_method", "ctm_model", "field_campaign",
           "satellite", "review", "other"}
DS_KINDS = {"reanalysis", "station", "satellite", "model_output", "emission_inventory", "field_campaign",
            "survey", "other"}
SOURCE_GROUPS = {"ground_truth", "weather", "aq_model", "satellite", "transport", "calendar", "news", "other"}
MAX_QUOTE = 600
DASHES = "‐‑‒–—―−⁃﹘﹣－"
NUMWORDS = "one two three four five six seven eight nine ten eleven twelve".split()


# ---------------------------------------------------------------- normalisation
def _clean(s: str) -> str:
    s = unicodedata.normalize("NFKC", s)
    s = "".join(c for c in s if c in "\n\t " or unicodedata.category(c) not in ("Cc", "Cf"))
    s = re.sub(r"−\s*(?=\d)", "-", s)          # "- 0.4" written with a true minus glyph
    s = s.translate({ord(c): "-" for c in DASHES})
    return _strip_margin(s)


def _strip_margin(s: str) -> str:
    """Drop ONLY whole lines that are a bare integer (manuscript margin line numbers). Numbers inside text lines stay."""
    return re.sub(r"(?m)^[^\S\n]*\d+[^\S\n]*(?:\n|$)", "", s)


HY = "\x00"  # marks a line-break hyphen ("-" + newline) in page text


def _page_norm(s: str) -> str:
    """Whitespace-free lower-case page text; a hyphen at a line end becomes the marker HY. Minus signs kept."""
    s = _clean(s)
    s = re.sub(r"-[ \t]*\n[ \t]*", HY, s)
    return re.sub(r"\s+", "", s).lower()


def _quote_norm(s: str) -> str:
    return re.sub(r"\s+", "", _clean(s)).lower()


def find_quote(quote: str, page_text: str) -> bool:
    """Verbatim search tolerant of line-break hyphenation, decided per occurrence: a '-' in the quote matches a
    real hyphen or a line-break hyphen; a line-break hyphen in the page may be absent from the quote (word
    re-joined). Nothing else is tolerated, and a lost minus fails (see guard)."""
    qn = _quote_norm(quote)
    if not qn:
        return False
    pv = _page_norm(page_text)
    parts = [("[-" + HY + "]") if c == "-" else re.escape(c) for c in qn]
    pat = re.compile((HY + "?").join(parts))
    pos = 0
    while True:
        m = pat.search(pv, pos)
        if not m:
            return False
        j = m.start()
        # minus guard: quote begins with a digit but the page has a sign minus in front of it
        if qn[0].isdigit() and j > 0 and pv[j - 1] in "-" + HY and (j < 2 or not pv[j - 2].isalnum()):
            pos = j + 1
            continue
        return True


# ---------------------------------------------------------------- numbers
def _num_candidates(x: float) -> list[str]:
    a = abs(float(x))
    c = {format(a, "g"), repr(a), f"{a:.1f}", f"{a:.2f}", f"{a:.3f}", f"{a:.0f}" if a == int(a) else repr(a)}
    if a == int(a):
        c |= {str(int(a)), f"{int(a):,}".replace(",", "")}
    c |= {s.rstrip("0").rstrip(".") if "." in s else s for s in list(c)}
    return sorted({s for s in c if s}, key=len, reverse=True)


def number_in_quote(x: float, quote: str) -> bool:
    """True if |x| occurs in the quote as a standalone number with the matching sign (ranges are positive)."""
    q = _clean(quote)
    q = re.sub(r"(?<=\d),(?=\d{3}\b)", "", q)
    # "r = - 0.16" / "(– 0.4" / "of − 3": minus + space + digit after = ( of or a comparison is a sign, not a range
    q = re.sub(r"((?:=|\(|\bof|[<>\u2264\u2265])\s*)-\s+(?=\d)", r"\1-", q)
    want_neg = float(x) < 0
    for c in _num_candidates(x):
        for m in re.finditer(r"(?<![0-9.])" + re.escape(c) + r"(?![0-9]|\.[0-9])", q):
            k = m.start()
            neg = k > 0 and q[k - 1] == "-" and not (k > 1 and (q[k - 2].isalnum() or q[k - 2] in "%)"))
            if float(x) == 0 or neg == want_neg:
                return True
    return False


# ---------------------------------------------------------------- core check
def load_term_map(path: Path = TERM_MAP) -> tuple[dict[str, str], set[str]]:
    iri_prefix, labels = {}, set()
    for r in csv.DictReader(open(path, encoding="utf-8")):
        if r["external_iri"]:
            iri_prefix[r["external_iri"]] = r["external_prefix"]
        labels.add(r["local_label"])
    return iri_prefix, labels


def _is_num(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def check_paper(data: dict, pages: dict[int, str], iri_prefix: dict[str, str], labels: set[str]) -> dict:
    """Return {'claims': {claim_id: [errors]}, 'datasets': {dataset_id: [errors]}, 'top': [errors]}."""
    res = {"claims": {}, "datasets": {}, "top": []}
    for k in ("openalex_id", "doi", "extractor", "extracted_at", "datasets", "claims"):
        if k not in data:
            res["top"].append(f"missing top-level key {k}")
    if res["top"]:
        return res

    def quote_errors(q, page, errs, what):
        if not isinstance(q, str) or not q.strip():
            errs.append(f"{what}: empty quote"); return
        if len(q) > MAX_QUOTE:
            errs.append(f"{what}: quote longer than {MAX_QUOTE} chars")
        if not isinstance(page, int) or isinstance(page, bool):
            errs.append(f"{what}: page not int"); return
        if page not in pages:
            errs.append(f"{what}: page {page} not in paper text"); return
        if not find_quote(q, pages[page]):
            errs.append(f"{what}: quote NOT found verbatim on page {page}")

    ds_ids = set()
    for i, d in enumerate(data["datasets"]):
        did = d.get("dataset_id", f"?{i}")
        errs = res["datasets"].setdefault(did, [])
        if did in ds_ids:
            errs.append("duplicate dataset_id")
        ds_ids.add(did)
        for k in ("dataset_id", "name", "provider", "variables", "kind", "source_group", "spatial", "temporal",
                  "url_or_doi", "page", "quote"):
            if k not in d:
                errs.append(f"missing {k}")
        if errs:
            continue
        if not isinstance(d["name"], str) or not d["name"].strip():
            errs.append("empty name")
        if not isinstance(d["variables"], list) or not all(isinstance(v, str) for v in d["variables"]):
            errs.append("variables must be list[str]")
        if d["kind"] not in DS_KINDS:
            errs.append(f"bad kind {d['kind']!r}")
        if d["source_group"] not in SOURCE_GROUPS:
            errs.append(f"bad source_group {d['source_group']!r}")
        t = d["temporal"]
        if t is not None and (not isinstance(t, dict) or set(t) != {"from", "to", "resolution"}):
            errs.append("temporal must be null or {from,to,resolution}")
        quote_errors(d["quote"], d["page"], errs, "dataset")

    for i, c in enumerate(data["claims"]):
        cid = c.get("claim_id", f"?{i}")
        errs = res["claims"].setdefault(cid, [])
        need = ("claim_id", "cause", "effect", "direction", "lag", "magnitude", "condition", "region", "period",
                "study_design", "evidence_eco", "page", "quote", "is_own_finding", "dataset_ids",
                "cause_term", "effect_term")
        miss = [k for k in need if k not in c]
        if miss:
            errs.append(f"missing {miss}"); continue
        if not str(cid).startswith(str(data["openalex_id"]) + "#c"):
            errs.append("claim_id must be <openalex_id>#c<n>")
        for side in ("cause", "effect"):
            s = c[side]
            if not (isinstance(s, dict) and isinstance(s.get("label"), str) and s["label"].strip()):
                errs.append(f"{side}.label missing")
            elif s.get("kind") not in KINDS:
                errs.append(f"{side}.kind bad {s.get('kind')!r}")
            t = c[side + "_term"]
            if t is not None and t not in labels:
                errs.append(f"{side}_term {t!r} not a local_label in term_map")
        if c["direction"] not in DIRECTIONS:
            errs.append(f"bad direction {c['direction']!r}")
        if c["study_design"] not in DESIGNS:
            errs.append(f"bad study_design {c['study_design']!r}")
        if not isinstance(c["is_own_finding"], bool):
            errs.append("is_own_finding must be bool")
        eco = c["evidence_eco"]
        if eco not in iri_prefix:
            errs.append(f"evidence_eco {eco!r} not in term_map")
        elif iri_prefix[eco] != "eco":
            errs.append(f"evidence_eco {eco!r} is not an ECO term")
        if not isinstance(c["dataset_ids"], list):
            errs.append("dataset_ids must be list")
        else:
            for x in c["dataset_ids"]:
                if x not in ds_ids:
                    errs.append(f"dataset_id {x!r} does not resolve")
        r = c["region"]
        if r is not None and (not isinstance(r, dict) or set(r) != {"label", "country_iso3", "lat", "lon"}):
            errs.append("region must be null or {label,country_iso3,lat,lon}")
        p = c["period"]
        if p is not None and (not isinstance(p, dict) or set(p) != {"from", "to"}):
            errs.append("period must be null or {from,to}")
        quote_errors(c["quote"], c["page"], errs, "claim")
        q = c["quote"] if isinstance(c["quote"], str) else ""
        m = c["magnitude"]
        if m is not None:
            if not isinstance(m, dict) or not {"value", "unit", "ci_low", "ci_high", "metric"} <= set(m):
                errs.append("magnitude must have value,unit,ci_low,ci_high,metric")
            else:
                if m["metric"] not in METRICS:
                    errs.append(f"bad magnitude.metric {m['metric']!r}")
                vals = [m[k] for k in ("value", "ci_low", "ci_high") if m[k] is not None]
                if not vals:
                    errs.append("magnitude has no numbers")
                for k in ("value", "ci_low", "ci_high"):
                    v = m[k]
                    if v is None:
                        continue
                    if not _is_num(v):
                        errs.append(f"magnitude.{k} not a number")
                    elif not number_in_quote(v, q):
                        errs.append(f"magnitude.{k}={v} not in quote (sign-aware)")
        lv = c.get("levels")
        if lv is not None:
            if not isinstance(lv, dict) or not {"before", "after", "unit"} <= set(lv):
                errs.append("levels must have before,after,unit")
            else:
                for k in ("before", "after"):
                    if not _is_num(lv[k]):
                        errs.append(f"levels.{k} not a number")
                    elif not number_in_quote(lv[k], q):
                        errs.append(f"levels.{k}={lv[k]} not in quote (sign-aware)")
        lg = c["lag"]
        if lg is not None:
            if not isinstance(lg, dict) or not {"value", "unit", "quote_supports"} <= set(lg):
                errs.append("lag must have value,unit,quote_supports")
            elif lg["quote_supports"] is not True:
                errs.append("lag present but quote_supports is not true (lag only if stated)")
            else:
                v = lg["value"]
                ok = (_is_num(v) and number_in_quote(v, q)) or (
                    isinstance(v, str) and (v.lower() in q.lower()))
                if not ok and _is_num(v) and v == int(v) and 1 <= v <= 12:
                    ok = re.search(r"\b" + NUMWORDS[int(v) - 1] + r"\b", q.lower()) is not None
                if not ok:
                    errs.append(f"lag value {v!r} not in quote")
    return res


# ---------------------------------------------------------------- IO
def load_pages(oid: str) -> dict[int, str]:
    p = TEXT / f"{oid}.jsonl"
    if not p.exists():
        return {}
    return {j["page"]: j["text"] for j in (json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip())}


def check_file(path: Path, iri_prefix, labels) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        return {"claims": {}, "datasets": {}, "top": [f"invalid JSON: {e}"]}
    oid = data.get("openalex_id", path.stem)
    res = check_paper(data, load_pages(oid), iri_prefix, labels)
    if oid != path.stem:
        res["top"].append(f"openalex_id {oid} != file name {path.stem}")
    return res


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("files", nargs="*")
    ap.add_argument("--report", default=str(REPORT))
    a = ap.parse_args()
    files = [Path(f) for f in a.files] or sorted(PAPERS.glob("*.json"))
    iri_prefix, labels = load_term_map()
    rows, bad_lines, tot = [], [], [0, 0, 0, 0]
    for f in files:
        r = check_file(f, iri_prefix, labels)
        cb = {k: v for k, v in r["claims"].items() if v}
        db = {k: v for k, v in r["datasets"].items() if v}
        nc, nd = len(r["claims"]), len(r["datasets"])
        rows.append((f.stem, nc - len(cb), len(cb), nd - len(db), len(db), len(r["top"])))
        for e in r["top"]:
            bad_lines.append(f"- {f.stem}: {e}")
        for k, v in {**cb, **db}.items():
            for e in v:
                bad_lines.append(f"- {f.stem} {k}: {e}")
        for i, n in enumerate(rows[-1][1:5]):
            tot[i] += n
    out = ["# Claim check report", "", "| paper | claims ok | claims fail | datasets ok | datasets fail | top-level errors |",
           "|---|---|---|---|---|---|"]
    out += [f"| {a_} | {b} | {c} | {d} | {e} | {g} |" for a_, b, c, d, e, g in rows]
    out += [f"| **total** | {tot[0]} | {tot[1]} | {tot[2]} | {tot[3]} | |", "", "## Failures", ""]
    out += bad_lines or ["none"]
    Path(a.report).parent.mkdir(parents=True, exist_ok=True)
    Path(a.report).write_text("\n".join(out) + "\n", encoding="utf-8")
    print(f"papers={len(files)} claims ok={tot[0]} fail={tot[1]}; datasets ok={tot[2]} fail={tot[3]}; report -> {a.report}")
    return 1 if (tot[1] or tot[3] or any(r[5] for r in rows)) else 0


if __name__ == "__main__":
    sys.exit(main())
