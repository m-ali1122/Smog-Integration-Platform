"""Each KG integrity check must fire on a known-bad record (CENTRAL §4), and stay silent on a good one."""
import importlib.util, sys
from pathlib import Path
import pandas as pd
import pyoxigraph as ox
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from kg import kglib as K  # noqa: E402

_s = importlib.util.spec_from_file_location("verify_kg", ROOT / "scripts/62_verify_kg.py")
V = importlib.util.module_from_spec(_s); _s.loader.exec_module(V)
_e = importlib.util.spec_from_file_location("lit_edges", ROOT / "scripts/61_literature_edges.py")
E = importlib.util.module_from_spec(_e); _e.loader.exec_module(E)

PAGE = {1: "Wind speed was negatively correlated with PM2.5 (r = -0.45) in winter."}
OUT = ROOT / "kg/out"


def claim(**kw):
    d = dict(claim_id="W1#c1", paper_id="W1", page=1, quote="Wind speed was negatively correlated with PM2.5",
             cause_concept_id="wind-speed", effect_concept_id="pm2-5", edge_id="e-1", direction="decreases",
             is_own_finding=True, study_design="observational_timeseries", country_iso3="IND", source_groups=[])
    d.update(kw); return d


def edge(**kw):
    d = dict(edge_id="e-1", cause_concept_id="wind-speed", effect_concept_id="pm2-5", n_claims=1, claim_ids=["W1#c1"])
    d.update(kw); return d


def test_quotes_fire():
    good = pd.DataFrame([claim()])
    assert V.check_quotes(good, lambda p: PAGE) == []
    assert V.check_quotes(pd.DataFrame([claim(quote="Wind speed was positively correlated with PM2.5")]), lambda p: PAGE)
    assert V.check_quotes(pd.DataFrame([claim(page=9)]), lambda p: PAGE)
    # minus sign guard inherited from the extraction checker
    assert V.check_quotes(pd.DataFrame([claim(quote="r = 0.45) in winter")]), lambda p: PAGE)


def test_edge_provenance_fires():
    c = pd.DataFrame([claim()])
    assert V.check_edge_provenance(pd.DataFrame([edge()]), c) == []
    assert V.check_edge_provenance(pd.DataFrame([edge(claim_ids=[], n_claims=0)]), c)             # no claims
    assert V.check_edge_provenance(pd.DataFrame([edge(claim_ids=["W9#c1"])]), c)                  # claim does not exist
    assert V.check_edge_provenance(pd.DataFrame([edge(n_claims=3)]), c)                           # count mismatch
    assert V.check_edge_provenance(pd.DataFrame([edge()]), pd.DataFrame([claim(quote="  ")]))     # no quote


def test_concept_refs_fire():
    concepts = pd.DataFrame({"concept_id": ["wind-speed", "pm2-5"]})
    assert V.check_claims_have_concepts(pd.DataFrame([claim()]), concepts) == []
    assert V.check_claims_have_concepts(pd.DataFrame([claim(effect_concept_id="ghost")]), concepts)
    assert V.check_edges_concepts(pd.DataFrame([edge(cause_concept_id="ghost")]), concepts)


def mk_store(quads):
    st = ox.Store()
    st.extend(ox.Quad(ox.NamedNode(s), ox.NamedNode(p), ox.NamedNode(o) if o.startswith("http") else ox.Literal(o),
                      ox.NamedNode(K.GRAPH + "paper/W1")) for s, p, o in quads)
    return st


def test_iri_namespace_fires():
    ok = mk_store([(K.ID + "claim/a", K.RDF + "type", K.SMOG + "Claim")])
    assert V.check_iris(ok) == []
    bad = mk_store([(K.ID + "claim/a", "http://evil.example/p", K.SMOG + "Claim")])
    assert V.check_iris(bad) == ["http://evil.example/p"]
    # imported TBox graphs are exempt, ABox graphs are not
    st = ox.Store(); st.add(ox.Quad(ox.NamedNode("http://x.org/a"), ox.NamedNode(K.RDF + "type"), ox.NamedNode("http://x.org/B"),
                                    ox.NamedNode(K.GRAPH + "tbox/foo")))
    assert V.check_iris(st) == []


def test_dangling_fires():
    P = K.paper_iri("W1")
    good = mk_store([(P, K.RDF + "type", K.FABIO + "JournalArticle"), (K.claim_iri("W1#c1"), K.RDF + "type", K.SMOG + "Claim"),
                     (K.claim_iri("W1#c1"), K.PROV + "wasDerivedFrom", P)])
    assert V.check_dangling(good) == []
    # claim points at a paper node that has no rdf:type -> dangling object AND claim without paper
    bad = mk_store([(K.claim_iri("W1#c1"), K.RDF + "type", K.SMOG + "Claim"), (K.claim_iri("W1#c1"), K.PROV + "wasDerivedFrom", P)])
    assert len(V.check_dangling(bad)) >= 2
    # edge with no supporting claim
    orphan = mk_store([(K.edge_iri("e-1"), K.RDF + "type", K.SMOG + "LiteratureEdge")])
    assert any("edge without claim" in b for b in V.check_dangling(orphan))


def test_store_vs_tables_fires():
    st = mk_store([(K.claim_iri("W1#c1"), K.RDF + "type", K.SMOG + "Claim")])
    c, e, k = pd.DataFrame([claim()]), pd.DataFrame(columns=["a"]), pd.DataFrame(columns=["a"])
    assert V.check_store_matches_tables(st, c, e, k) == []
    assert V.check_store_matches_tables(st, pd.concat([c, c]), e, k)


def test_edge_rule_tier_logic():
    """Known-bad inputs must NOT become rule edges: reviews/citing claims, low-venue papers, contradicted direction."""
    def papers(n, review=False):
        return pd.DataFrame({"paper_id": [f"W{i}" for i in range(n)], "year": 2020, "is_review": review})
    def cl(n, direction="decreases", own=True, design="observational_timeseries"):
        return pd.DataFrame([dict(claim_id=f"W{i}#c1", paper_id=f"W{i}", cause_concept_id="a", effect_concept_id="b",
                                  direction=(direction[i] if isinstance(direction, list) else direction), is_own_finding=own,
                                  study_design=design, country_iso3="PAK", source_groups=[]) for i in range(n)])
    def scored(n, v):
        return pd.DataFrame({"openalex_id": [f"W{i}" for i in range(n)], "s_venue": v, "s_impact": 15.0})
    tier = lambda c, p, s: E.build_edges(c, p, s)[0].tier.iloc[0]
    assert tier(cl(4), papers(4), scored(4, 25.0)) == "rule"                                       # positive control
    assert tier(cl(4, own=False), papers(4), scored(4, 25.0)) == "candidate"                       # citing claims count 0
    assert tier(cl(4, design="review"), papers(4), scored(4, 25.0)) == "candidate"                 # review design counts 0
    assert tier(cl(4), papers(4, review=True), scored(4, 25.0)) == "candidate"                     # review papers count 0
    assert tier(cl(4), papers(4), scored(4, 8.0)) == "candidate"                                   # venue below 16
    assert tier(cl(5, ["decreases", "decreases", "decreases", "decreases", "increases"]), papers(5), scored(5, 25.0)) == "rule"   # 80% agree
    assert tier(cl(5, ["decreases", "decreases", "decreases", "increases", "increases"]), papers(5), scored(5, 25.0)) == "candidate"  # 60%
    assert tier(cl(4, "no_effect"), papers(4), scored(4, 25.0)) == "candidate"                     # no_effect never a rule
    # duplicate claims from ONE paper are one independent paper
    one = pd.concat([cl(1)] * 5).assign(claim_id=[f"W0#c{i}" for i in range(5)])
    e, _ = E.build_edges(one, papers(1), scored(1, 25.0))
    assert e.n_support.iloc[0] == 1 and e.tier.iloc[0] == "candidate"


@pytest.mark.skipif(not (OUT / "store").exists(), reason="KG not built")
def test_real_kg_is_clean():
    claims, edges, concepts = (pd.read_parquet(OUT / f"{n}.parquet") for n in ("claims", "edges", "concepts"))
    st = ox.Store.read_only(str(OUT / "store"))
    assert V.check_edge_provenance(edges, claims) == []
    assert V.check_claims_have_concepts(claims, concepts) == []
    assert V.check_iris(st) == [] and V.check_dangling(st) == []
    assert V.check_quotes(claims) == []


# The N-Quads dump is the app's fallback when kg/out/store/ is absent (fresh clone), so it must parse back.
def _nq_parses(data: bytes) -> bool:
    import pyoxigraph as ox
    try:
        ox.Store().load(data, format=ox.RdfFormat.N_QUADS)
        return True
    except SyntaxError:
        return False


def test_nq_parser_rejects_relative_iri():
    bad = b"<#> <http://www.w3.org/2000/01/rdf-schema#label> \"x\" <https://smog-kg.local/graph/t> .\n"
    assert not _nq_parses(bad)


@pytest.mark.skipif(not (OUT / "smog-kg.nq").exists(), reason="KG dump not built")
def test_nq_dump_reloads():
    assert _nq_parses((OUT / "smog-kg.nq").read_bytes())
