"""Shared helpers for the KG build (vocab, slugs, IRIs). Contract: kg/CONTRACT.md."""
from __future__ import annotations
import re, hashlib, unicodedata

SMOG = "https://smog-kg.local/ns/"
ID = "https://smog-kg.local/id/"
GRAPH = "https://smog-kg.local/graph/"
RDF = "http://www.w3.org/1999/02/22-rdf-syntax-ns#"
RDFS = "http://www.w3.org/2000/01/rdf-schema#"
OWL = "http://www.w3.org/2002/07/owl#"
SKOS = "http://www.w3.org/2004/02/skos/core#"
XSD = "http://www.w3.org/2001/XMLSchema#"
PROV = "http://www.w3.org/ns/prov#"
DCT = "http://purl.org/dc/terms/"
FABIO = "http://purl.org/spar/fabio/"
RO = "http://purl.obolibrary.org/obo/RO_"

# RO predicates. Decision 0004: nodes are variables, so the default is RO_0002566 (causally influences); sign via
# local subproperties (declared in kg/smog_kg_tbox.ttl, subPropertyOf RO_0002566, closeMatch RO_0002304/5).
RO_INFLUENCES = RO + "0002566"
RO_POS, RO_NEG = RO + "0002304", RO + "0002305"
P_POS, P_NEG = SMOG + "positivelyInfluences", SMOG + "negativelyInfluences"
PREDICATE = {"increases": P_POS, "decreases": P_NEG, "associated": RO_INFLUENCES,
             "nonlinear": RO_INFLUENCES, "mixed": RO_INFLUENCES}  # no_effect: no causal triple asserted

# Namespaces a node/IRI may live in (kg/CONTRACT.md + ontology/CONTRACT.md). Anything else is a violation.
ALLOWED_PREFIXES = (
    SMOG, ID, GRAPH, RDF, RDFS, OWL, SKOS, XSD, PROV, DCT, FABIO,
    "http://purl.org/spar/cito/", "http://www.w3.org/ns/sosa/", "http://www.w3.org/ns/ssn/",
    "http://www.w3.org/2006/time#", "http://www.opengis.net/ont/geosparql#",
    "http://purl.obolibrary.org/obo/",          # ENVO, ChEBI, RO, ECO, APOLLO_SV (OBO Foundry)
    "https://vocab.nerc.ac.uk/standard_name/",   # CF Standard Names
    "http://sweetontology.net/", "https://w3id.org/sweet/", "http://qudt.org/vocab/", "https://qudt.org/vocab/",
    "http://schema.org/", "https://schema.org/", "https://www.iptc.org/std/", "http://cv.iptc.org/",
    "http://id.nlm.nih.gov/mesh/", "http://purl.org/nanopub/", "http://www.nanopub.org/",
    "https://doi.org/", "https://openalex.org/",
)

CATEGORY_OF_KIND = {"met_variable": "meteorology", "emission_source": "emission_source", "pollutant": "pollutant",
                    "circulation": "transport", "event": "policy_event", "other": "other"}
SOUTH_ASIA = {"PAK", "IND", "BGD", "NPL"}


def slug(s: str) -> str:
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-") or "x"


def edge_id(cause: str, effect: str) -> str:
    return "e-" + hashlib.sha1(f"{cause}|{effect}".encode()).hexdigest()[:12]


def iri_ok(iri: str) -> bool:
    return iri.startswith(ALLOWED_PREFIXES)


def paper_iri(pid): return f"{ID}paper/{pid}"
def claim_iri(cid): return f"{ID}claim/{cid.replace('#', '_')}"
def concept_iri(cid): return f"{ID}concept/{cid}"
def dataset_iri(pid, did): return f"{ID}dataset/{pid}_{did}"
def edge_iri(eid): return f"{ID}edge/{eid}"
def paper_graph(pid): return f"{GRAPH}paper/{pid}"
