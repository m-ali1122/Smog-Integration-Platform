"""ontology/gap_inventory.csv: every cause/effect label the extractors left without a term (null cause_term/effect_term),
normalised and clustered into concepts. Concepts come from ontology/label_rules.csv where a rule matches (any confidence),
otherwise from the label with qualifiers and region words stripped. resolved_term/where show what the normaliser now maps it to."""
import csv, re, sys, collections, importlib
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "scripts"))
N = importlib.import_module("33_normalise_labels")
REGION = r"\b(delhi|ncr|india|indian|indo-gangetic plain|igp|punjab|haryana|pakistan|pakistani|china|chinese|east asia|east asian|south asia|south asian|nepal|kathmandu|dhaka|kolkata|lumbini|singapore|europe|european|london|north america|north american|tibetan plateau|himalay\w*|northern|western|eastern|southern|bangladesh|lahore|arctic|global|regional|local)\b"
def norm(l):
    l = l.lower(); l = re.sub(r"\([^)]*\)", " ", l)
    l = re.sub(r"\d+([.,]\d+)?\s*(%|d\b|h\b|x\b)?", " ", l); l = re.sub(REGION, " ", l)
    l = re.sub(r"\b(increase[sd]?|decrease[sd]?|reduction[s]?|reduced|higher|lower|enhanced|in|of|the|at|over|from|to|during|by|under|with|and)\b", " ", l)
    return re.sub(r"[^a-z0-9+\- ]+", " ", l).split() and " ".join(re.sub(r"[^a-z0-9+\- ]+", " ", l).split())
def main():
    terms, rules = N.load_terms(), N.load_rules()
    for r in rules: terms.setdefault(r["term_local_label"], {"external_prefix": "?"})
    cl = collections.defaultdict(lambda: dict(labels=collections.Counter(), claims=set(), papers=set(), term=collections.Counter()))
    for d, c, side in N.slots():
        if c.get(side + "_term"): continue
        lab = c[side]["label"]; low = lab.lower(); comp = bool(N.COMPOUND.search(re.sub(r"\([^)]*\)", "", low)))
        concept = None; term = ""
        for r in rules:
            if r["term_local_label"] in terms and (not comp or r["compound_ok"] == "1") and r["_rx"].search(low):
                concept, term = r["concept"], (r["term_local_label"] if r["confidence"] >= N.MIN_CONF else ""); break
        if concept is None: concept = norm(lab) or low
        e = cl[concept]; e["labels"][lab] += 1; e["claims"].add(c["claim_id"] + side); e["papers"].add(d["openalex_id"]); e["term"][term] += 1
    tm = N.load_terms()
    out = []
    for k, e in cl.items():
        t = e["term"].most_common(1)[0][0]
        where = "unresolved" if not t else ("local smog: class" if tm.get(t, {}).get("external_prefix") == "smog" else "external " + tm[t]["external_prefix"])
        out.append(dict(concept=k, example_labels=" | ".join(l[:60] for l, _ in e["labels"].most_common(4)), n_claims=len(e["claims"]), n_papers=len(e["papers"]), resolved_term=t, resolved_where=where))
    out.sort(key=lambda r: (-r["n_papers"], -r["n_claims"], r["concept"]))
    w = csv.DictWriter(open(ROOT / "ontology/gap_inventory.csv", "w", newline=""), fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
    big = [r for r in out if r["n_papers"] >= 2]
    print(len(out), "concepts;", len(big), "with >=2 papers;", sum(r["resolved_where"] != "unresolved" for r in big), "of those resolved")
    for r in big: 
        if r["resolved_where"] == "unresolved": print("  UNRESOLVED", r["n_papers"], r["n_claims"], r["concept"], "|", r["example_labels"][:90])
if __name__ == "__main__": main()
