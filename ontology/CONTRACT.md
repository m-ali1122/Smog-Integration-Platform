# ontology/ contract

Inherits `CENTRAL.md` §1.3: **credible external ontologies only.** CHIP, NAaaS and this project are not authorities.

## Candidate stack (to be verified by the ontology worker → `ontology/SOURCES.md`)

Each entry must be verified for: maintaining body, current version + date, licence, a resolvable namespace IRI,
and an example term that resolves. Drop any candidate that fails, and log it.

| Need | Candidate | Authority |
|---|---|---|
| Observations, sensors, sampling | SOSA/SSN | W3C + OGC Recommendation |
| Climate/met variable names | CF Standard Name Table (v95, 2026-09-16) | CF Conventions community (WMO/CMIP adoption claim unverified; cite only what SOURCES.md verifies) |
| Environmental entities and processes (smog, haze, wildfire, aerosol) | ENVO | OBO Foundry |
| Chemical species (PM constituents, O3, NO2, SO2, BC) | ChEBI | EMBL-EBI / OBO Foundry |
| Causal relations (causally upstream of, positively/negatively influences) | RO (Relation Ontology) | OBO Foundry |
| Evidence type of a claim (observational, modelling, review…) | ECO (Evidence & Conclusion Ontology) | OBO Foundry |
| Provenance | PROV-O | W3C Recommendation |
| Time, lags, intervals | OWL-Time | W3C + OGC Recommendation |
| Units / quantities | QUDT (and UCUM codes) | QUDT.org / Regenstrief |
| Places, geometry | GeoSPARQL + GeoNames / geoBoundaries ids | OGC / GeoNames / William & Mary |
| Earth-science concepts not covered above | SWEET | ESIP (originally NASA JPL) |
| Bibliographic records, citation intent | FaBiO, CiTO (SPAR), DCTerms | SPAR / DCMI |
| News articles | schema.org `NewsArticle` | schema.org (W3C CG) |
| News topic classes | IPTC Media Topics | IPTC (international news standard) |
| Claim packaging (assertion + provenance + pubinfo) | Nanopublication pattern | nanopub.net (used in life sciences) |
| Air-quality categories (not an ontology; a standard) | WHO AQG 2021, US EPA AQI breakpoints, Pakistan NEQS | WHO / US EPA / Pak-EPA |

## Rules

- Mapping file `ontology/term_map.csv`: `local_label, external_prefix, external_iri, external_label, match
  (exact|close|broad|narrow per SKOS), checked_at, source (OLS4|BioPortal|vocab page URL)`. Look terms up with
  OLS4 (reuse `CHIP_pitch/scripts/ols_search.py` via `vendor/`). Never type IRIs from memory.
- Local extension namespace: `https://smog-kg.local/ns/` (prefix `smog:`). Every `smog:` class or property has
  `rdfs:subClassOf` / `rdfs:subPropertyOf` / `skos:closeMatch` to an external term, plus a `dcterms:source`
  (paper or decision record) saying why it was needed.
- UI shows the plain label first and the technical term in brackets (CHIP_pitch rule), and credits the
  original ontology.
