"""Map cause/effect labels that the extractors left without a term to term_map.csv labels (no paper JSON is edited).
Order: (1) extractor's own *_term (method exact), (2) label equals a term_map local_label (exact),
(3) ontology/label_rules.csv: manual rows first, then rules in file order; confidence >= MIN_CONF; labels listing several
variables (', ' / ' and ' / ' vs ') are only mapped when the rule row says compound_ok=1. (4) otherwise unmapped: never guessed.
Writes extraction/label_map.csv. Run: .venv/bin/python scripts/33_normalise_labels.py"""
import csv, glob, json, re, collections
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
MIN_CONF = 0.6
COMPOUND = re.compile(r",\s|\sand\s|\svs\.?\s|;")

def load_terms():
    t = {}
    for r in csv.DictReader(open(ROOT / "ontology/term_map.csv")):
        t.setdefault(r["local_label"], r)          # first row wins (e.g. black carbon: ChEBI before SWEET)
    return t

def load_rules():
    rows = list(csv.DictReader(open(ROOT / "ontology/label_rules.csv")))
    rows.sort(key=lambda r: 0 if r["kind"] == "manual" else 1)   # stable: manual first, then file order
    for r in rows: r["_rx"] = re.compile(r["regex"]); r["confidence"] = float(r["confidence"])
    return rows

def map_label(label, terms, rules, given=None):
    """-> (term_local_label, method, confidence, rule_id) or (None, 'unmapped', 0, '')"""
    if given and given in terms: return given, "exact", 1.0, ""
    low = label.strip().lower()
    for k in terms:
        if k.lower() == low: return k, "exact", 1.0, ""
    comp = bool(COMPOUND.search(re.sub(r"\([^)]*\)", "", low)))   # parenthetical qualifiers do not make a label compound
    for r in rules:
        if r["confidence"] < MIN_CONF or r["term_local_label"] not in terms: continue
        if comp and r["compound_ok"] != "1": continue
        if r["_rx"].search(low): return r["term_local_label"], r["kind"], r["confidence"], r["rule_id"]
    return None, "unmapped", 0.0, ""

def slots():
    for f in sorted(glob.glob(str(ROOT / "extraction/papers/*.json"))):
        d = json.load(open(f))
        for cl in d["claims"]:
            for side in ("cause", "effect"):
                yield d, cl, side

def doi_by_term():
    terms, rules = load_terms(), load_rules()
    for r in rules: terms.setdefault(r["term_local_label"], {})   # local classes are added to term_map after this call
    cnt = collections.defaultdict(collections.Counter); doi = {}
    for d, cl, side in slots():
        if cl.get(side + "_term"): continue
        t, m, c, rid = map_label(cl[side]["label"], terms, rules)
        if t and m != "exact": cnt[t][d["openalex_id"]] += 1; doi[d["openalex_id"]] = d["doi"]
    return {t: [doi[p] for p, _ in c.most_common() if doi.get(p)] for t, c in cnt.items()}

def main():
    terms, rules = load_terms(), load_rules()
    out, tot, before, after = [], 0, 0, 0
    for d, cl, side in slots():
        tot += 1; given = cl.get(side + "_term")
        before += bool(given and given in terms)
        t, m, c, rid = map_label(cl[side]["label"], terms, rules, given)
        after += bool(t)
        out.append(dict(claim_id=cl["claim_id"], side=side, raw_label=cl[side]["label"], term_local_label=t or "",
                        external_iri=terms[t]["external_iri"] if t else "", method=m, confidence=c, rule_id=rid))
    w = csv.DictWriter(open(ROOT / "extraction/label_map.csv", "w", newline=""), fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
    print(f"slots {tot}: mapped before {before} ({100*before/tot:.1f}%), after {after} ({100*after/tot:.1f}%)")
    print(collections.Counter(r["method"] for r in out))
if __name__ == "__main__": main()
