"""API tests against the tiny fixture in tests/fixtures/kg_out (contract columns)."""
import os
from pathlib import Path

os.environ["SMOGKG_KG_OUT"] = str(Path(__file__).parent / "fixtures" / "kg_out")

import pytest
from fastapi.testclient import TestClient

from app.backend.main import app

@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def test_health(client):
    j = client.get("/api/health").json()
    assert j["ok"] is True and "schema_version" in j


def test_stats(client):
    j = client.get("/api/stats").json()
    assert j["papers"] == 2 and j["claims"] == 6 and j["edges"] == 4 and j["rule_edges"] == 3
    assert j["year_min"] == 2020 and j["year_max"] == 2022 and j["countries"] == 3
    assert j["pdf_pages_cited"] == 6 and j["places"] == 18


def test_facets_only_values_with_data(client):
    j = client.get("/api/facets").json()
    assert {x["value"] for x in j["direction"]} == {"increases", "decreases"}
    assert j["year"] == {"min": 2020, "max": 2022}
    j2 = client.get("/api/facets?country=PAK").json()
    assert {x["value"] for x in j2["country"]} >= {"PAK", "CHN"}  # own facet not self-restricted
    assert {x["value"] for x in j2["direction"]} == {"increases"}


def test_graph_and_filters_reduce(client):
    j = client.get("/api/graph").json()
    assert len(j["edges"]) == 4 and len(j["nodes"]) == 5
    e = next(x for x in j["edges"] if x["id"] == "e1")
    assert set(e) >= {"id", "source", "target", "direction", "weight", "tier", "n_support", "n_claims_filtered"}
    assert e["n_claims_filtered"] == 3
    assert set(j["nodes"][0]) >= {"id", "label", "category", "iri", "n_claims", "n_papers"}
    j2 = client.get("/api/graph?country=PAK").json()
    assert len(j2["edges"]) == 1 and j2["edges"][0]["n_claims_filtered"] == 2
    assert len(client.get("/api/graph?tier=rule").json()["edges"]) == 3
    assert len(client.get("/api/graph?own_only=true").json()["edges"]) == 4
    assert client.get("/api/graph?own_only=true").json()["edges"][0]["n_claims_filtered"] <= 3
    assert len(client.get("/api/graph?min_papers=2").json()["edges"]) == 1
    assert len(client.get("/api/graph?category=emission_source").json()["edges"]) == 1
    assert len(client.get("/api/graph?source_group=reanalysis").json()["edges"]) == 1
    assert len(client.get("/api/graph?year_from=2022").json()["edges"]) == 3
    assert len(client.get("/api/graph?q=wind").json()["edges"]) == 2
    assert len(client.get("/api/graph?limit=2").json()["edges"]) == 2
    f1 = client.get("/api/graph?focus=wind_speed&depth=1").json()
    assert {e["id"] for e in f1["edges"]} == {"e3", "e4"}
    f2 = client.get("/api/graph?focus=wind_speed&depth=2").json()
    assert {e["id"] for e in f2["edges"]} == {"e3", "e4", "e2"}


def test_edge_concept(client):
    j = client.get("/api/edge/e1").json()
    assert j["edge"]["design_mix"] == {"observational": 2}
    assert j["cause"]["concept_id"] == "crop_burning" and len(j["claims"]) == 3
    c = j["claims"][0]
    assert {"paper_title", "venue_name", "year", "doi", "pdf_url", "quote", "page"} <= set(c)
    assert c["pdf_url"] == "/api/pdf/W1"
    assert client.get("/api/edge/nope").status_code == 404
    k = client.get("/api/concept/pm2.5").json()
    assert len(k["in_edges"]) == 2 and k["out_edges"] == []
    assert client.get("/api/concept/nope").status_code == 404


def test_claims_papers(client):
    j = client.get("/api/claims").json()
    assert j["total"] == 6 and len(j["items"]) == 6
    assert client.get("/api/claims?limit=2&offset=4").json()["items"].__len__() == 2
    assert client.get("/api/claims?study_design=modelling").json()["total"] == 2
    assert client.get("/api/claims?direction=decreases").json()["total"] == 1
    p = client.get("/api/papers").json()
    assert p["total"] == 2
    assert client.get("/api/papers?country=CHN").json()["total"] == 1
    d = client.get("/api/paper/W1").json()
    assert d["paper"]["paper_id"] == "W1" and len(d["claims"]) == 3 and len(d["datasets"]) == 1
    assert d["pdf_url"] == "/api/pdf/W1" and client.get("/api/paper/W2").json()["pdf_url"] is None
    assert client.get("/api/paper/Wxx").status_code == 404


def test_pdf_rejects_traversal_and_unknown(client):
    for bad in ["..%2F..%2Fetc%2Fpasswd", "..", "W1/../../x", "W999", "%2e%2e%2fCENTRAL.md"]:
        assert client.get(f"/api/pdf/{bad}").status_code in (404, 405), bad
    assert client.get("/api/pdf/W2").status_code == 404  # no pdf for the paper
    assert client.get("/api/pdf/W1").status_code == 404  # table row but file absent in fixture


def test_places_series_standards(client):
    pl = client.get("/api/places").json()
    assert len(pl) == 18 and {"place_id", "has_ground_truth", "has_cams", "has_weather", "has_fire"} <= set(pl[0])
    s = client.get("/api/series?place_id=PAK/punjab/lahore&from=2023-01-01&to=2023-01-31").json()
    assert s["place"]["name"] == "Lahore" and 0 < len(s["rows"]) <= 31
    assert {"date", "pm25_ground", "pm25_cams", "blh_mean_m", "fire_count_100km"} <= set(s["rows"][0])
    assert "pm25_ground" in s["sources"] or "blh_mean_m" in s["sources"]
    assert client.get("/api/series?place_id=XXX").status_code == 404
    st = client.get("/api/standards").json()
    assert len(st) > 0 and "class_name" in st[0]


def test_news(client):
    j = client.get("/api/news/smog-mentions?from=2022-11-01&to=2022-11-30").json()
    assert "note" in j and all({"date", "n_articles", "n_smog"} <= set(r) for r in j["rows"])
    assert all("2022-11-01" <= r["date"] <= "2022-11-30" for r in j["rows"])


def test_sample_chain(client):
    j = client.get("/api/sample-chain").json()
    assert 1 <= len(j["paths"]) <= 5
    p = j["paths"][0]
    assert 2 <= len(p["edges"]) <= 3 and p["nodes"][-1]["id"] == "pm2.5"
    assert len(p["nodes"]) == len(p["edges"]) + 1


Q = "SELECT ?s ?l WHERE { ?s <http://www.w3.org/2004/02/skos/core#prefLabel> ?l }"

def test_sparql_select_ask(client):
    j = client.post("/api/sparql", json={"query": Q}).json()
    assert len(j["results"]["bindings"]) == 2
    assert client.post("/api/sparql", json={"query": "ASK { ?s ?p ?o }"}).json()["boolean"] is True


@pytest.mark.parametrize("bad", [
    "INSERT DATA { <http://a> <http://b> <http://c> }",
    "DELETE WHERE { ?s ?p ?o }",
    "LOAD <http://example.org/x>",
    "CLEAR ALL",
    "PREFIX x: <http://x/> # c\nDROP ALL",
    "CONSTRUCT { ?s ?p ?o } WHERE { ?s ?p ?o }",
    "",
])
def test_sparql_rejects_non_select(client, bad):
    r = client.post("/api/sparql", json={"query": bad})
    assert r.status_code == 400
    # known-bad really did not change the store
    assert len(client.post("/api/sparql", json={"query": Q}).json()["results"]["bindings"]) == 2


def test_cache_repeat_identical(client):
    a = client.get("/api/graph?country=PAK").content
    assert client.get("/api/graph?country=PAK").content == a


def test_spa_fallback_and_api_404(client, tmp_path, monkeypatch):
    import app.backend.main as m
    (tmp_path / "index.html").write_text("<html>spa</html>")
    monkeypatch.setattr(m, "DIST", tmp_path)
    assert "spa" in client.get("/kg/explorer").text
    assert client.get("/api/does-not-exist").status_code == 404
    assert client.get("/..%2f..%2fCENTRAL.md").text.startswith("<html>spa")  # never leaks files outside dist
