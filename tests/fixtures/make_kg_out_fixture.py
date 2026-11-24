"""Build the tiny kg/out fixture (contract columns exactly). Run: .venv/bin/python tests/fixtures/make_kg_out_fixture.py"""
from pathlib import Path
import pandas as pd

OUT = Path(__file__).parent / "kg_out"
OUT.mkdir(parents=True, exist_ok=True)

papers = pd.DataFrame([
    dict(paper_id="W1", doi="10.1/a", title="Stubble burning and Lahore smog", year=2020, venue_name="Atmos Env", publisher="Elsevier",
         cited_by_count=50, fwci=2.0, sjr_best_quartile="Q1", is_review=False, region_tags=["south_asia"], pdf_relpath="corpus/pdfs/W1.pdf", n_pages=10, n_claims=3, n_datasets=1),
    dict(paper_id="W2", doi="10.1/b", title="Boundary layer height and PM2.5", year=2022, venue_name="Sci Total Env", publisher="Elsevier",
         cited_by_count=10, fwci=1.0, sjr_best_quartile="Q1", is_review=False, region_tags=["china"], pdf_relpath=None, n_pages=8, n_claims=2, n_datasets=0),
])
cl = []
def claim(i, pid, cause, ck, effect, ek, edge, direction, design, country, page, own, sg, year, q):
    cl.append(dict(claim_id=i, paper_id=pid, cause_label=cause, cause_kind="x", effect_label=effect, effect_kind="y",
        cause_concept_id=cause.lower().replace(" ", "_"), effect_concept_id=effect.lower().replace(" ", "_"), edge_id=edge,
        direction=direction, lag_json='{"days":2}', magnitude_value=1.5, magnitude_unit="ug/m3", magnitude_metric="mean", levels_json=None,
        condition=None, region_label="Lahore", country_iso3=country, lat=31.5, lon=74.3, period_from="2018", period_to="2019",
        study_design=design, evidence_eco="ECO:0000000", page=page, quote=q, is_own_finding=own, dataset_ids=["d1"] if sg else [],
        source_groups=sg, dataset_names=["DS"] if sg else [], year=year))
claim("c1", "W1", "Crop burning", 0, "PM2.5", 0, "e1", "increases", "observational", "PAK", 3, True, ["satellite_fire"], 2020, "Burning raised PM2.5 strongly.")
claim("c2", "W1", "Crop burning", 0, "PM2.5", 0, "e1", "increases", "modelling", "IND", 4, True, [], 2020, "Model shows smog from burning.")
claim("c3", "W1", "Crop burning", 0, "PM2.5", 0, "e1", "increases", "observational", "PAK", 5, False, ["satellite_fire"], 2020, "Earlier work agrees.")
claim("c4", "W2", "Boundary layer height", 0, "PM2.5", 0, "e2", "decreases", "observational", "CHN", 2, True, ["reanalysis"], 2022, "Low BLH traps pollutants.")
claim("c5", "W2", "Wind speed", 0, "Boundary layer height", 0, "e3", "increases", "observational", "CHN", 6, True, [], 2022, "Wind deepens the layer.")
claim("c6", "W2", "Temperature", 0, "Wind speed", 0, "e4", "increases", "modelling", "CHN", 7, True, [], 2022, "Warm days windier.")
claims = pd.DataFrame(cl)
claims["magnitude_value"] = claims.magnitude_value.astype(float)

concepts = pd.DataFrame([
    ("crop_burning", "Crop burning", "http://purl.obolibrary.org/obo/ENVO_1", "crop burning", "envo", "emission_source", 3, 1),
    ("pm2.5", "PM2.5", "http://purl.obolibrary.org/obo/CHEBI_1", "particulate matter", "chebi", "pollutant", 4, 2),
    ("boundary_layer_height", "Boundary layer height", None, None, "smog", "meteorology", 2, 1),
    ("wind_speed", "Wind speed", None, None, "cf", "meteorology", 2, 1),
    ("temperature", "Temperature", None, None, "cf", "meteorology", 1, 1),
], columns=["concept_id", "label", "external_iri", "external_label", "ontology_prefix", "category", "n_claims", "n_papers"])
claims["cause_concept_id"] = claims.cause_concept_id.replace({"pm2.5": "pm2.5"})
claims["effect_concept_id"] = claims.effect_concept_id

def E(eid, c, e, d, nc, ns, w, tier, ctry, sg):
    return dict(edge_id=eid, cause_concept_id=c, effect_concept_id=e, direction=d, ro_predicate="http://purl.obolibrary.org/obo/RO_0002213",
        n_claims=nc, n_support=ns, n_contra=0, n_papers=ns, mean_venue=0.8, mean_impact=0.5, design_mix_json='{"observational":2}',
        region_match=0.5, consistency=1.0, weight=w, tier=tier, countries=ctry, source_groups=sg, year_min=2020, year_max=2022)
edges = pd.DataFrame([
    E("e1", "crop_burning", "pm2.5", "increases", 3, 2, 0.8, "rule", ["PAK", "IND"], ["satellite_fire"]),
    E("e2", "boundary_layer_height", "pm2.5", "decreases", 1, 1, 0.6, "rule", ["CHN"], ["reanalysis"]),
    E("e3", "wind_speed", "boundary_layer_height", "increases", 1, 1, 0.7, "rule", ["CHN"], []),
    E("e4", "temperature", "wind_speed", "increases", 1, 1, 0.3, "candidate", ["CHN"], []),
])
datasets = pd.DataFrame([dict(paper_id="W1", dataset_id="d1", name="MODIS fires", provider="NASA", kind="satellite", source_group="satellite_fire",
    spatial="Punjab", t_from="2018", t_to="2019", resolution="daily", page=3, quote="We used MODIS.")])
for n, d in dict(papers=papers, claims=claims, concepts=concepts, edges=edges, datasets=datasets).items():
    d.to_parquet(OUT / f"{n}.parquet", index=False)
(OUT / "smog-kg.nq").write_text(
    '<http://ex.org/c/crop_burning> <http://www.w3.org/2004/02/skos/core#prefLabel> "Crop burning" <http://ex.org/g/W1> .\n'
    '<http://ex.org/c/pm25> <http://www.w3.org/2004/02/skos/core#prefLabel> "PM2.5" <http://ex.org/g/W1> .\n')
print("fixture written")
