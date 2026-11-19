#!/usr/bin/env python3
"""Validate extraction/papers/<paper_id>.json against docs/EXTRACTION-CONTRACT.md.

Hard errors (exit 1): schema violations, closed-vocabulary violations, dangling entity refs,
and any evidence quote that cannot be found verbatim in the paper text.

Quote matching is deliberately strict on content, lenient only on PDF artefacts: Unicode NFKC
(ligatures), Cc/Cf control chars stripped, dash/quote/minus variants unified, line-break hyphenation
dashes removed, and ALL whitespace removed before substring search. A quote may contain '...' to join
non-contiguous segments; each segment (>= 12 chars) must be found, in order, on the same page window.
Page mismatch (found, but not within +-1 of the stated page) is a warning, not an error.

Usage: validate_extraction.py FILE [FILE ...]      (or --all)
       --json  emit a machine-readable summary line per file
"""
import json, re, sys, unicodedata
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STUDY_DESIGNS = set("""systematic_review meta_analysis narrative_review cohort case_control cross_sectional RCT
clinical_trial_nonrandomized case_series case_report ecological_time_series spatial_analysis modelling forecasting
phylogenetic_genomic laboratory_in_vitro animal_model entomological_field entomological_lab economic_evaluation
surveillance_report guideline outbreak_investigation other""".split())
ENTITY_TYPES = set("""Disease ClinicalForm Virus Serotype Genotype ViralProtein HostGene Vector Endosymbiont Host Symptom
WarningSign LabFinding Complication DiagnosticTest Drug ClinicalManagement Vaccine VectorControl Insecticide
InsecticideResistanceMechanism BreedingHabitat ClimateVariable EnvironmentalFactor SocioeconomicFactor RiskFactor
ImmuneMechanism Outcome EpiMeasure Model Dataset Organization Location Other""".split())
PREDICATES = set("""causes has_serotype has_genotype transmitted_by transmission_route vector_competence_for occurs_in
breeds_in resistant_to resistance_mechanism has_symptom has_complication progresses_to predicts_severity
risk_factor_for protective_against diagnoses cross_reacts_with treats contraindicated_in targets interacts_with
mediates vaccine_efficacy_against adverse_effect approved_in recommended_by reduces associated_with increases
decreases optimal_range_for forecasts uses_data_from burden_in reports issues_guidance introduced_into
co_circulates_with coinfection_with part_of""".split())
EPI_MEASURES = set("""cases deaths incidence_rate case_fatality_rate hospitalisations severe_cases seroprevalence
serotype_proportion infections_estimated symptomatic_infections_estimated DALYs economic_cost expansion_factor R0 Rt
house_index container_index breteau_index pupal_index ovitrap_index vector_density mosquito_infection_rate
lab_positivity_rate population_at_risk attack_rate other""".split())
POLARITY = {"positive", "negative", "null"}
CERTAINTY = {"established", "reported", "suggested", "hypothesized"}
PROVENANCE = {"primary_finding", "cited", "review_synthesis", "guideline"}
CASE_DEFS = {"suspected", "probable", "confirmed", "lab_confirmed", "severe", "clinical", "reported", "unspecified"}
QUAL_KEYS = {"location", "period", "population", "effect_measure", "value", "ci_low", "ci_high", "unit", "p_value",
             "lag", "threshold", "direction", "serotype", "serostatus", "study_design", "n", "note"}
RES_KINDS = {"dataset", "code", "sequence", "supplement", "portal"}

TRANS = str.maketrans({c: "-" for c in "‐‑‒–—―−­"} |
                      {c: "'" for c in "‘’‚‛′`´"} |
                      {c: '"' for c in "“”„‟″"} | {"·": ".", "•": "."})


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKC", s)
    s = "".join(c for c in s if c in "\n\f" or unicodedata.category(c) not in ("Cc", "Cf"))
    s = s.translate(TRANS)
    s = re.sub(r"\s+", "", s)
    s = s.replace("-", "")   # all dash variants (unified above) removed on BOTH sides: tolerates line-break
                             # hyphenation and dashes split at line ends; deleting a char class from both
                             # strings preserves every existing substring match, so it never un-validates a quote
    return s.lower()


@lru_cache(maxsize=8)
def pages(paper_id: str):
    out = []
    for sub in ("text", "text_layout"):
        p = ROOT / "corpus" / sub / f"{paper_id}.txt"
        out.append([norm(pg) for pg in p.read_text().split("\f")] if p.exists() else [])
    return out  # [reading-order pages, layout pages]


MAX_ELISION = 300  # normalised (whitespace-free) chars allowed between "..." segments


def find_quote(paper_id, quote, page):
    """Return (found: bool, page_found: int|None)."""
    segs = [norm(s) for s in re.split(r"\.\.\.|…|\[\.\.\.\]", quote)]
    segs = [s for s in segs if len(s) >= 12] or [norm(quote)]
    for variant in pages(paper_id):
        if not variant:
            continue
        # search the stated page window first, then the whole document
        order = list(range(len(variant)))
        if isinstance(page, int) and 1 <= page <= len(variant):
            order.sort(key=lambda i: abs(i - (page - 1)))
        for i in order:
            window = "".join(variant[max(0, i - 1): i + 2]) if len(segs) > 1 else variant[i] + (variant[i + 1][:400] if i + 1 < len(variant) else "")
            pos, ok = 0, True
            for k, s in enumerate(segs):
                j = window.find(s, pos)
                # '...' may only elide WITHIN one passage: successive segments must lie within MAX_ELISION
                # normalised chars, so segments cannot be stitched across columns/paragraphs into a fake claim
                while j >= 0 and k > 0 and j - pos > MAX_ELISION:
                    j = -1
                if j < 0:
                    ok = False; break
                pos = j + len(s)
            if ok:
                return True, i + 1
    return False, None


def validate(path: Path):
    errs, warns = [], []
    try:
        d = json.loads(path.read_text())
    except Exception as e:
        return [f"invalid JSON: {e}"], [], {}
    pid = d.get("paper_id")
    if pid != path.stem:
        errs.append(f"paper_id {pid!r} != filename stem {path.stem!r}")
    if not (ROOT / "corpus" / "text" / f"{path.stem}.txt").exists():
        errs.append("no corpus text for this paper_id")
    for k in ("bibliographic", "study", "data_availability", "entities", "claims", "epi_records"):
        if k not in d:
            errs.append(f"missing top-level key {k}")
    if errs:
        return errs, warns, {}
    st = d["study"]
    if st.get("design") not in STUDY_DESIGNS:
        errs.append(f"study.design {st.get('design')!r} not in STUDY_DESIGNS")
    da = d["data_availability"] or {}
    for r in da.get("resources") or []:
        if r.get("kind") not in RES_KINDS:
            errs.append(f"data_availability resource kind {r.get('kind')!r}")
    if da.get("statement_quote"):
        ok, _ = find_quote(path.stem, da["statement_quote"], None)
        if not ok:
            errs.append("data_availability.statement_quote not found verbatim in text")

    ents = {}
    for e in d["entities"]:
        if not isinstance(e, dict) or not e.get("id") or not e.get("label"):
            errs.append(f"entity missing id/label: {e}"); continue
        if e["id"] in ents:
            errs.append(f"duplicate entity id {e['id']}")
        if e.get("type") not in ENTITY_TYPES:
            errs.append(f"entity {e['id']} type {e.get('type')!r} not in ENTITY_TYPES")
        ents[e["id"]] = e

    def check_ev(where, ev):
        if not isinstance(ev, dict) or not isinstance(ev.get("quote"), str) or len(ev["quote"].strip()) < 15:
            errs.append(f"{where}: evidence.quote missing/too short"); return
        if len(ev["quote"]) > 600:
            errs.append(f"{where}: quote > 600 chars")
        ok, pg = find_quote(path.stem, ev["quote"], ev.get("page"))
        if not ok:
            errs.append(f"{where}: QUOTE NOT FOUND: {ev['quote'][:90]!r}")
        elif isinstance(ev.get("page"), int) and abs(pg - ev["page"]) > 1:
            warns.append(f"{where}: quote found on page {pg}, stated {ev['page']}")

    for i, c in enumerate(d["claims"]):
        w = f"claim[{i}]"
        for k in ("subject", "object"):
            if c.get(k) not in ents:
                errs.append(f"{w}: {k} {c.get(k)!r} is not an entity id")
        if c.get("predicate") not in PREDICATES:
            errs.append(f"{w}: predicate {c.get('predicate')!r} not in PREDICATES")
        if c.get("polarity") not in POLARITY: errs.append(f"{w}: polarity {c.get('polarity')!r}")
        if c.get("certainty") not in CERTAINTY: errs.append(f"{w}: certainty {c.get('certainty')!r}")
        if c.get("provenance") not in PROVENANCE: errs.append(f"{w}: provenance {c.get('provenance')!r}")
        q = c.get("qualifiers") or {}
        bad = set(q) - QUAL_KEYS
        if bad: errs.append(f"{w}: unknown qualifier keys {sorted(bad)}")
        for k in ("value", "ci_low", "ci_high"):
            if q.get(k) is not None and not isinstance(q[k], (int, float)):
                errs.append(f"{w}: qualifiers.{k} must be a number or null, got {q[k]!r}")
        if any(v == "null" for v in q.values()):
            errs.append(f"{w}: string 'null' used instead of JSON null")
        check_ev(w, c.get("evidence"))

    for i, r in enumerate(d["epi_records"]):
        w = f"epi[{i}]"
        if r.get("measure") not in EPI_MEASURES: errs.append(f"{w}: measure {r.get('measure')!r}")
        v, lo, hi = r.get("value"), r.get("ci_low"), r.get("ci_high")
        if v is None:  # range-only ("67-80%": both bounds) or one-sided ("over 5 million": ci_low; "<0.2%": ci_high)
            if not (isinstance(lo, (int, float)) or isinstance(hi, (int, float))):
                errs.append(f"{w}: value is null, so at least one of ci_low/ci_high must be a number")
        elif not isinstance(v, (int, float)): errs.append(f"{w}: value must be a number or null, got {v!r}")
        if r.get("case_definition") not in CASE_DEFS: errs.append(f"{w}: case_definition {r.get('case_definition')!r}")
        if r.get("provenance") not in PROVENANCE: errs.append(f"{w}: provenance {r.get('provenance')!r}")
        if not r.get("location"): errs.append(f"{w}: location required")
        check_ev(w, r.get("evidence"))

    stats = dict(entities=len(ents), claims=len(d["claims"]), epi=len(d["epi_records"]))
    return errs, warns, stats


def main(argv):
    as_json = "--json" in argv
    files = [a for a in argv if not a.startswith("--")]
    if "--all" in argv:
        files = sorted((ROOT / "extraction" / "papers").glob("*.json"))
    bad = 0
    for f in map(Path, files):
        errs, warns, stats = validate(f)
        bad += bool(errs)
        if as_json:
            print(json.dumps(dict(file=f.name, ok=not errs, errors=len(errs), warnings=len(warns), **stats)))
            continue
        print(f"{'OK  ' if not errs else 'FAIL'} {f.name} {stats} errors={len(errs)} warnings={len(warns)}")
        for e in errs[:60]: print("   ERROR", e)
        for w in warns[:20]: print("   warn ", w)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main(sys.argv[1:])
