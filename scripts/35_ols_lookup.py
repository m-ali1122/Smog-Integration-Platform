"""Live OLS4 lookup; saves raw response to ontology/cache/ols_<ont>_<slug>.json (format read by check_term_map.py).
usage: 35_ols_lookup.py 'query|ontology' ...   (prints top hits)"""
import json, re, sys, pathlib, requests
CACHE = pathlib.Path(__file__).resolve().parents[1] / "ontology" / "cache"
def lookup(q, ont, rows=6):
    slug = re.sub(r"[^a-z0-9]+", "_", q.lower()).strip("_")
    f = CACHE / f"ols_{ont}_{slug}.json"
    if f.exists(): return json.loads(f.read_text())["response"]["docs"]
    r = requests.get("https://www.ebi.ac.uk/ols4/api/search", timeout=40, params={
        "q": q, "ontology": ont, "rows": rows, "fieldList": "iri,label,ontology_name,description,short_form,synonym"})
    r.raise_for_status(); j = r.json(); f.write_text(json.dumps(j))
    return j["response"]["docs"]
if __name__ == "__main__":
    for a in sys.argv[1:]:
        q, _, ont = a.partition("|")
        print("##", a)
        for d in lookup(q, ont or "envo"):
            print("  ", d["short_form"], "|", d.get("label"), "|", (d.get("description") or [""])[0][:90])
