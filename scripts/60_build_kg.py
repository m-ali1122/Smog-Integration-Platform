#!/usr/bin/env python3
"""Build kg/out/{papers,claims,concepts,datasets}.parquet and the pyoxigraph store + N-Quads dump.

Inputs only what exists: extraction/papers/*.json, extraction/label_map.csv, ontology/term_map.csv,
corpus/{candidates,venues}.parquet, corpus/manifest.csv. Edges are added by scripts/61_literature_edges.py
(which also fills claims.edge_id and adds edge nodes to the store). Idempotent: rebuilds kg/out/store from scratch.
"""
from __future__ import annotations
import argparse, collections, json, shutil, sys
from pathlib import Path
import pandas as pd
import pyoxigraph as ox

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from lib.paths import KG, EXTRACTION, ONTOLOGY, CORPUS  # noqa: E402
from kg import kglib as K  # noqa: E402

OUT = KG / "out"
TBOX_FILES = [("local", ONTOLOGY / "smog_local.ttl"), ("kg", KG / "smog_kg_tbox.ttl"),
              ("prov", ONTOLOGY / "cache/ns_prov.ttl"), ("sosa", ONTOLOGY / "cache/ns_sosa.ttl"),
              ("ssn", ONTOLOGY / "cache/ns_ssn.ttl"), ("cito", ONTOLOGY / "cache/spar_cito.ttl"),
              ("fabio", ONTOLOGY / "cache/spar_fabio.ttl")]
# Base IRI each file was published at. Without it, relative IRIs such as <#> in the PROV-O
# file stay relative, and the N-Quads dump cannot be parsed back (seen 2026-11-30).
TBOX_BASE = {"local": "https://smog-kg.local/ns/", "kg": "https://smog-kg.local/ns/",
             "prov": "http://www.w3.org/ns/prov", "sosa": "http://www.w3.org/ns/sosa/",
             "ssn": "http://www.w3.org/ns/ssn/", "cito": "http://purl.org/spar/cito",
             "fabio": "http://purl.org/spar/fabio"}


def nn(v):
    return None if v is None or (isinstance(v, float) and pd.isna(v)) else v


def load_concepts_map():
    lm = pd.read_csv(EXTRACTION / "label_map.csv")
    tm = pd.read_csv(ONTOLOGY / "term_map.csv")
    tmi = {r.local_label: r for r in tm.itertuples()}
    iri_info = {r.external_iri: r for r in tm.itertuples() if isinstance(r.external_iri, str)}
    # local label -> iri (label_map is authoritative; brick kiln has no IRI)
    lab2iri = {}
    for r in lm.itertuples():
        if isinstance(r.term_local_label, str):
            lab2iri.setdefault(r.term_local_label, r.external_iri if isinstance(r.external_iri, str) else None)
    # merge only labels that share the same external_iri: canonical = most frequent label for that IRI
    freq = lm.term_local_label.value_counts()
    by_iri = collections.defaultdict(list)
    for lab, iri in lab2iri.items():
        if iri:
            by_iri[iri].append(lab)
    canon = {}
    merged = {}
    for iri, labs in by_iri.items():
        c = max(labs, key=lambda l: (freq[l], l))
        for l in labs:
            canon[l] = c
        if len(labs) > 1:
            merged[iri] = labs
    return lm, tmi, iri_info, lab2iri, canon, merged


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    lm, tmi, iri_info, lab2iri, canon, merged = load_concepts_map()
    lm_idx = {(r.claim_id, r.side): r for r in lm.itertuples()}

    cand = pd.read_parquet(CORPUS / "candidates.parquet").set_index("openalex_id")
    ven = pd.read_parquet(CORPUS / "venues.parquet").set_index("venue_id")
    man = pd.read_csv(CORPUS / "manifest.csv").set_index("openalex_id")

    paper_rows, claim_rows, ds_rows = [], [], []
    concept_info = {}           # concept_id -> dict(label, iri, kinds Counter, claims set, papers set, mapped)
    files = sorted((EXTRACTION / "papers").glob("W*.json"))
    skipped = []
    for f in files:
        d = json.loads(f.read_text())
        pid = d["openalex_id"]
        if pid not in cand.index:
            skipped.append((pid, "not in candidates")); continue
        c = cand.loc[pid]
        vq = ven.sjr_best_quartile.get(c.venue_id) if c.venue_id in ven.index else None
        pdfp = nn(man.pdf_path.get(pid)) if pid in man.index else None
        if pdfp and not (ROOT / pdfp).exists():
            pdfp = None
        year = int(c.year) if nn(c.year) is not None else None
        ds_by_id = {x["dataset_id"]: x for x in d["datasets"]}
        paper_rows.append(dict(
            paper_id=pid, doi=(nn(c.doi) or d.get("doi") or "").lower().replace("https://doi.org/", "") or None,
            title=c.title, year=year, venue_name=nn(c.venue_name), publisher=nn(c.publisher),
            cited_by_count=nn(c.cited_by_count), fwci=nn(c.fwci), sjr_best_quartile=nn(vq),
            is_review=bool(c.is_review), region_tags=json.loads(c.region_tags) if isinstance(c.region_tags, str) else list(c.region_tags or []),
            pdf_relpath=pdfp, n_pages=int(man.pages.get(pid)) if pid in man.index and nn(man.pages.get(pid)) is not None else None,
            n_claims=len(d["claims"]), n_datasets=len(d["datasets"])))
        for x in d["datasets"]:
            t = x.get("temporal") or {}
            ds_rows.append(dict(paper_id=pid, dataset_id=x["dataset_id"], name=x["name"], provider=x["provider"],
                                kind=x["kind"], source_group=x["source_group"], spatial=x["spatial"],
                                t_from=t.get("from"), t_to=t.get("to"), resolution=t.get("resolution"),
                                page=x["page"], quote=x["quote"]))
        for cl in d["claims"]:
            ids = {}
            for side in ("cause", "effect"):
                r = lm_idx[(cl["claim_id"], side)]
                if isinstance(r.term_local_label, str):
                    lab = canon.get(r.term_local_label, r.term_local_label)
                    cid, mapped = K.slug(lab), True
                    iri = lab2iri[lab] if lab in lab2iri else None
                else:   # unmapped: keep the raw label as its own concept, no ontology link, prefixed to avoid collisions
                    lab, cid, mapped, iri = r.raw_label, "raw-" + K.slug(r.raw_label), False, None
                ids[side] = cid
                ci = concept_info.setdefault(cid, dict(label=lab, iri=iri, kinds=collections.Counter(),
                                                       claims=set(), papers=set(), mapped=mapped))
                ci["kinds"][cl[side]["kind"]] += 1
                ci["claims"].add(cl["claim_id"]); ci["papers"].add(pid)
            dss = [ds_by_id[i] for i in cl["dataset_ids"] if i in ds_by_id]
            mg, rg, pr = cl["magnitude"] or {}, cl["region"] or {}, cl["period"] or {}
            claim_rows.append(dict(
                claim_id=cl["claim_id"], paper_id=pid, cause_label=cl["cause"]["label"], cause_kind=cl["cause"]["kind"],
                effect_label=cl["effect"]["label"], effect_kind=cl["effect"]["kind"],
                cause_concept_id=ids["cause"], effect_concept_id=ids["effect"], edge_id=None,
                direction=cl["direction"], lag_json=json.dumps(cl["lag"]) if cl["lag"] else None,
                magnitude_value=mg.get("value"), magnitude_unit=mg.get("unit"), magnitude_metric=mg.get("metric"),
                levels_json=json.dumps(cl["levels"]) if cl.get("levels") else None, condition=cl["condition"],
                region_label=rg.get("label"), country_iso3=rg.get("country_iso3"), lat=rg.get("lat"), lon=rg.get("lon"),
                period_from=pr.get("from"), period_to=pr.get("to"), study_design=cl["study_design"],
                evidence_eco=cl["evidence_eco"], page=cl["page"], quote=cl["quote"], is_own_finding=cl["is_own_finding"],
                dataset_ids=list(cl["dataset_ids"]), source_groups=sorted({x["source_group"] for x in dss}),
                dataset_names=[x["name"] for x in dss], year=year,
                magnitude_ci_low=mg.get("ci_low"), magnitude_ci_high=mg.get("ci_high")))

    # ---- concepts
    crow = []
    for cid, ci in sorted(concept_info.items()):
        kind = max(ci["kinds"].items(), key=lambda kv: (kv[1], kv[0] == "other" and -1 or 0, kv[0]))[0]
        iri = ci["iri"]
        ti = iri_info.get(iri) if iri else None
        crow.append(dict(concept_id=cid, label=ci["label"], external_iri=iri,
                         external_label=nn(ti.external_label) if ti is not None else None,
                         ontology_prefix=(nn(ti.external_prefix) if ti is not None else (None if ci["mapped"] and not iri else None)),
                         category=K.CATEGORY_OF_KIND[kind], n_claims=len(ci["claims"]), n_papers=len(ci["papers"]),
                         match=nn(ti.match) if ti is not None else None, mapped=ci["mapped"]))
    concepts = pd.DataFrame(crow)
    concepts["ontology_prefix"] = concepts.ontology_prefix.fillna(
        concepts.mapped.map(lambda m: "smog" if m else "unmapped"))
    papers = pd.DataFrame(paper_rows).sort_values("paper_id")
    claims = pd.DataFrame(claim_rows).sort_values("claim_id")
    datasets = pd.DataFrame(ds_rows).sort_values(["paper_id", "dataset_id"])
    papers.to_parquet(OUT / "papers.parquet", index=False)
    claims.to_parquet(OUT / "claims.parquet", index=False)
    concepts.to_parquet(OUT / "concepts.parquet", index=False)
    datasets.to_parquet(OUT / "datasets.parquet", index=False)
    print(f"papers {len(papers)} claims {len(claims)} concepts {len(concepts)} datasets {len(datasets)}; "
          f"skipped {len(skipped)}; label merges by shared IRI: {merged}")
    build_store(papers, claims, concepts, datasets)


def L(s, dt=None):
    return ox.Literal(str(s), datatype=ox.NamedNode(dt)) if dt else ox.Literal(str(s))


def N(s):
    return ox.NamedNode(s)


def build_store(papers, claims, concepts, datasets):
    sp = OUT / "store"
    if sp.exists():
        shutil.rmtree(sp)
    st = ox.Store(str(sp))
    fails = []
    for name, p in TBOX_FILES:
        try:
            st.bulk_load(path=str(p), format=ox.RdfFormat.TURTLE, base_iri=TBOX_BASE[name],
                          to_graph=N(f"{K.GRAPH}tbox/{name}"), lenient=True)
        except Exception as e:  # logged and counted, not silent
            fails.append((name, str(e)[:120])); print("TBOX LOAD FAILED", name, e)
    Q = ox.Quad
    quads = []
    A = lambda g, s, p, o: quads.append(Q(N(s), N(p), o, N(g)))
    T = K.RDF + "type"
    gc = K.GRAPH + "concepts"
    for r in concepts.itertuples():
        s = K.concept_iri(r.concept_id)
        A(gc, s, T, N(K.SKOS + "Concept")); A(gc, s, K.SKOS + "prefLabel", L(r.label))
        A(gc, s, K.SMOG + "category", L(r.category))
        if isinstance(r.external_iri, str):
            A(gc, s, K.SKOS + ("exactMatch" if r.match == "exact" else "closeMatch"), N(r.external_iri))
    P = K.SMOG
    for r in papers.itertuples():
        g, s = K.paper_graph(r.paper_id), K.paper_iri(r.paper_id)
        A(g, s, T, N(K.FABIO + "JournalArticle")); A(g, s, K.DCT + "title", L(r.title))
        A(g, s, K.DCT + "identifier", L(r.doi or r.paper_id))
        if r.doi:
            A(g, s, K.DCT + "source", N("https://doi.org/" + r.doi))
        if r.year:
            A(g, s, K.DCT + "issued", L(int(r.year), K.XSD + "gYear"))
        if r.venue_name:
            A(g, s, K.DCT + "isPartOf", L(r.venue_name))
        A(g, s, P + "isReview", L(str(bool(r.is_review)).lower(), K.XSD + "boolean"))
    for r in datasets.itertuples():
        g, s = K.paper_graph(r.paper_id), K.dataset_iri(r.paper_id, r.dataset_id)
        A(g, s, T, N(P + "Dataset")); A(g, s, K.DCT + "title", L(r.name))
        A(g, s, K.PROV + "wasDerivedFrom", N(K.paper_iri(r.paper_id)))
        A(g, s, P + "kind", L(r.kind)); A(g, s, P + "sourceGroup", L(r.source_group))
        A(g, s, P + "page", L(int(r.page), K.XSD + "integer")); A(g, s, P + "quote", L(r.quote))
        if isinstance(r.provider, str):
            A(g, s, K.DCT + "publisher", L(r.provider))
    for r in claims.itertuples():
        g, s = K.paper_graph(r.paper_id), K.claim_iri(r.claim_id)
        cs, es = K.concept_iri(r.cause_concept_id), K.concept_iri(r.effect_concept_id)
        A(g, s, T, N(P + "Claim"))
        A(g, s, P + "cause", N(cs)); A(g, s, P + "effect", N(es)); A(g, s, P + "direction", L(r.direction))
        pred = K.PREDICATE.get(r.direction)
        if pred:
            A(g, cs, pred, N(es))      # the assertion triple itself; lives in the paper's named graph
        A(g, s, K.PROV + "wasDerivedFrom", N(K.paper_iri(r.paper_id)))
        A(g, s, P + "page", L(int(r.page), K.XSD + "integer")); A(g, s, P + "quote", L(r.quote))
        A(g, s, P + "evidenceType", N(r.evidence_eco)); A(g, s, P + "studyDesign", L(r.study_design))
        A(g, s, P + "isOwnFinding", L(str(bool(r.is_own_finding)).lower(), K.XSD + "boolean"))
        for k, v in (("region", r.region_label), ("country", r.country_iso3), ("condition", r.condition),
                     ("lag", r.lag_json), ("levels", r.levels_json), ("magnitudeUnit", r.magnitude_unit),
                     ("magnitudeMetric", r.magnitude_metric), ("periodFrom", r.period_from), ("periodTo", r.period_to)):
            if isinstance(v, str) and v:
                A(g, s, P + k, L(v))
        if pd.notna(r.magnitude_value):
            A(g, s, P + "magnitudeValue", L(float(r.magnitude_value), K.XSD + "double"))
        for did in r.dataset_ids:
            A(g, s, P + "usesDataset", N(K.dataset_iri(r.paper_id, did)))
    st.bulk_extend(quads)
    st.flush()
    st.dump(str(OUT / "smog-kg.nq"), format=ox.RdfFormat.N_QUADS)
    print(f"store: {len(st)} quads; tbox load failures: {fails}")


if __name__ == "__main__":
    main()
