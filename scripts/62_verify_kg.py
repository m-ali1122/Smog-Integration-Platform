#!/usr/bin/env python3
"""Integrity checks for the KG (kg/CONTRACT.md). Each check is a pure function returning a list of violations, and each
has a known-bad test in tests/test_kg.py proving it fires. Exit 1 if any violation. Report: kg/out/verify_report.md"""
from __future__ import annotations
import argparse, importlib.util, json, sys
from pathlib import Path
import pandas as pd
import pyoxigraph as ox

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from lib.paths import KG, CORPUS_TEXT  # noqa: E402
from kg import kglib as K  # noqa: E402

OUT = KG / "out"
_spec = importlib.util.spec_from_file_location("check_claims", ROOT / "scripts/31_check_claims.py")
_cc = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(_cc)   # reuse find_quote (quote verification)


def load_pages(pid: str) -> dict[int, str]:
    p = CORPUS_TEXT / f"{pid}.jsonl"
    return {int(r["page"]): r["text"] for r in map(json.loads, p.read_text().splitlines() if p.exists() else [])}


def check_quotes(claims: pd.DataFrame, pages_of=load_pages) -> list[str]:
    bad, cache = [], {}
    for r in claims.itertuples():
        pages = cache.setdefault(r.paper_id, pages_of(r.paper_id))
        if r.page not in pages:
            bad.append(f"{r.claim_id}: page {r.page} missing from text")
        elif not _cc.find_quote(r.quote, pages[r.page]):
            bad.append(f"{r.claim_id}: quote not verbatim on page {r.page}")
    return bad


def check_edge_provenance(edges: pd.DataFrame, claims: pd.DataFrame) -> list[str]:
    """Every edge has >=1 supporting claim with paper+page+quote; edge.claim_ids == claims whose edge_id is the edge."""
    bad, by_edge = [], claims.groupby("edge_id").claim_id.apply(set).to_dict()
    cl = claims.set_index("claim_id")
    for r in edges.itertuples():
        ids = set(r.claim_ids)
        if not ids:
            bad.append(f"{r.edge_id}: no claims"); continue
        missing = ids - set(cl.index)
        if missing:
            bad.append(f"{r.edge_id}: claims not in claims table {sorted(missing)[:3]}")
        if by_edge.get(r.edge_id, set()) != ids:
            bad.append(f"{r.edge_id}: claim_ids disagree with claims.edge_id")
        if r.n_claims != len(ids):
            bad.append(f"{r.edge_id}: n_claims {r.n_claims} != {len(ids)}")
        for cid in ids & set(cl.index):
            c = cl.loc[cid]
            if not (isinstance(c.paper_id, str) and c.paper_id and pd.notna(c.page) and isinstance(c.quote, str) and c.quote.strip()):
                bad.append(f"{r.edge_id}: claim {cid} lacks paper/page/quote")
    return bad


def check_claims_have_concepts(claims: pd.DataFrame, concepts: pd.DataFrame) -> list[str]:
    known = set(concepts.concept_id)
    return [f"{r.claim_id}: concept {c!r} not in concepts" for r in claims.itertuples()
            for c in (r.cause_concept_id, r.effect_concept_id) if c not in known]


def check_edges_concepts(edges: pd.DataFrame, concepts: pd.DataFrame) -> list[str]:
    known = set(concepts.concept_id)
    return [f"{r.edge_id}: concept {c!r} not in concepts" for r in edges.itertuples()
            for c in (r.cause_concept_id, r.effect_concept_id) if c not in known]


def check_iris(store: ox.Store) -> list[str]:
    """Every NamedNode in subject/predicate/object/graph position of the ABox graphs is in an allowed namespace."""
    bad = set()
    for q in store:
        if isinstance(q.graph_name, ox.NamedNode) and q.graph_name.value.startswith(K.GRAPH + "tbox/"):
            continue   # imported vocabulary files legitimately mention their own external namespaces
        for t in (q.subject, q.predicate, q.object, q.graph_name):
            if isinstance(t, ox.NamedNode) and not K.iri_ok(t.value):
                bad.add(t.value)
    return sorted(bad)


def check_dangling(store: ox.Store) -> list[str]:
    """Instance IRIs (smog id namespace) used as objects must have an rdf:type; every claim/edge/dataset must be linked."""
    q = f"""SELECT DISTINCT ?o WHERE {{ ?s ?p ?o . FILTER(isIRI(?o) && STRSTARTS(STR(?o), "{K.ID}"))
             FILTER NOT EXISTS {{ ?o a ?t }} }}"""
    bad = [f"dangling object {r['o'].value}" for r in store.query(q, use_default_graph_as_union=True)]
    q2 = f"""SELECT DISTINCT ?c WHERE {{ ?c a <{K.SMOG}Claim> . FILTER NOT EXISTS {{ ?c <{K.PROV}wasDerivedFrom> ?p . ?p a <{K.FABIO}JournalArticle> }} }}"""
    bad += [f"claim without paper {r['c'].value}" for r in store.query(q2, use_default_graph_as_union=True)]
    q3 = f"""SELECT DISTINCT ?e WHERE {{ ?e a <{K.SMOG}LiteratureEdge> . FILTER NOT EXISTS {{ ?e <{K.PROV}wasDerivedFrom> ?c . ?c a <{K.SMOG}Claim> }} }}"""
    bad += [f"edge without claim {r['e'].value}" for r in store.query(q3, use_default_graph_as_union=True)]
    return bad


def check_store_matches_tables(store: ox.Store, claims, edges, concepts) -> list[str]:
    cnt = lambda t: next(iter(store.query(f"SELECT (COUNT(DISTINCT ?x) AS ?n) WHERE {{ ?x a <{t}> }}", use_default_graph_as_union=True)))["n"].value
    bad = []
    for name, t, n in (("claims", K.SMOG + "Claim", len(claims)), ("edges", K.SMOG + "LiteratureEdge", len(edges)),
                       ("concepts", K.SKOS + "Concept", len(concepts))):
        if int(cnt(t)) != n:
            bad.append(f"store has {cnt(t)} {name}, table has {n}")
    return bad


def main():
    argparse.ArgumentParser(description=__doc__).parse_args()
    claims, edges, concepts = (pd.read_parquet(OUT / f"{n}.parquet") for n in ("claims", "edges", "concepts"))
    st = ox.Store.read_only(str(OUT / "store"))
    res = {"quotes": check_quotes(claims), "edge_provenance": check_edge_provenance(edges, claims),
           "claim_concepts": check_claims_have_concepts(claims, concepts), "edge_concepts": check_edges_concepts(edges, concepts),
           "iri_namespaces": check_iris(st), "dangling": check_dangling(st), "store_vs_tables": check_store_matches_tables(st, claims, edges, concepts)}
    lines = ["# KG verification", ""] + [f"- {k}: {len(v)} violations" + ("" if not v else " e.g. " + "; ".join(v[:3])) for k, v in res.items()]
    (OUT / "verify_report.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    sys.exit(1 if any(res.values()) else 0)


if __name__ == "__main__":
    main()
