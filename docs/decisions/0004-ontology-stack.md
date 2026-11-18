# 0004 — Ontology stack v1 (verified 2026-11-04; see ontology/SOURCES.md)
Status: accepted (orchestrator).
- **Use:** SOSA/SSN, PROV-O, OWL-Time, GeoSPARQL 1.1, ENVO, ChEBI, RO, CF Standard Names v95, QUDT 3.5.3 + UCUM, FaBiO/CiTO, schema.org NewsArticle, IPTC Media Topics; GeoNames/geoBoundaries for places.
- **Partial:** ECO (author statement ECO_0000204 is exact; observational/statistical/review are gaps → smog: subclasses of the nearest ECO parent). Nanopublication pattern (assertion/provenance/pubinfo graphs) used as a pattern only (2013 community draft; schema at nanopub.net/nschema).
- **SWEET: fallback reference only**, cited via skos:closeMatch, never as the primary class. Reason: last release 2022, licence unconfirmed (NOASSERTION).
- **PM2.5/PM10:** a local class `smog:PM2_5` with skos:closeMatch to ENVO_01000415, because ENVO restricts it to solid particles while the literature's PM2.5 includes liquid aerosol. Same pattern for PM10 (ENVO_01000405).
- **Causal predicates:** our nodes are variables/characteristics, not processes. So the default is `RO_0002566` (causally influences), and the sign is carried by local subproperties `smog:positivelyInfluences` / `smog:negativelyInfluences` (rdfs:subPropertyOf RO_0002566, skos:closeMatch RO_0002304 / RO_0002305). The process-domain RO_0002411 family is not used directly.
- **Intensity classes:** store concentrations; derive classes from versioned tables (US EPA AQI 2024 revision and pre-2024; WHO AQG 2021 ITs; Pakistan NEQS 2013: PM2.5 24-hour 35 µg/m³).
- **Gaps → smog: extensions:** BiomassBurning, CropResidueBurning, BrickKiln, TemperatureInversion, DustStorm, BlackCarbon, SmogIntensityClass, and the ECO gaps. Each extends the parent listed in SOURCES.md.
**Undo.** Replace the local classes once ENVO/ECO add the terms.
