# ontology/SOURCES.md  -  verified external vocabularies and standards

Verified live on **2026-11-04**. Every fact below came from a fetched page, API response or file, and the raw
response is in `ontology/cache/` (file names are given in brackets). Nothing was taken from memory except where a
line says "NOT VERIFIED". Term mappings are in `ontology/term_map.csv` (91 rows; 57 OLS/CF/SWEET/IPTC IRIs were
re-checked by script against the cached lookups, and the same script fails on a planted fake IRI, so the check does fire).
`term_map.csv` has one column more than the contract (`note`, documented here).

Summary of recommendations

| Candidate | Verdict |
|---|---|
| SOSA/SSN, PROV-O, OWL-Time, GeoSPARQL | use |
| CF Standard Names | use (variable names for every met and pollutant measurement) |
| ENVO | use (smog, haze, fog, wildfire, aerosol, PM classes, boundary layer) |
| ChEBI | use (O3, NO2, SO2, CO only) |
| RO | use (exactly four relations) |
| ECO | use partially (author statement and a few parents; most of what we need is absent) |
| QUDT (+UCUM) | use |
| SWEET | use partially, as a fallback only (it has the terms ENVO lacks, but it is thinly maintained) |
| FaBiO, CiTO, DCTerms | use |
| schema.org NewsArticle | use |
| IPTC Media Topics | use (no smog topic; map to "air pollution") |
| Nanopublication pattern | use the pattern, not as a standard (see section 15) |
| GeoNames, geoBoundaries | use (checked briefly) |
| WHO AQG 2021, US EPA AQI (2024), Pakistan NEQS | use as the intensity-class standards (numbers in section 16) |

No candidate was dropped outright. Nothing failed the resolvable-IRI test, but two have caveats (OWL-Time is not the
newest W3C draft state, and the `www.nanopub.org` host no longer resolves).

---

## 1. SOSA/SSN (W3C + OGC)
- Body: W3C Spatial Data on the Web WG with OGC. W3C Recommendation **"Semantic Sensor Network Ontology", 2017-10-19**,
  OGC document number 16-079 (shown in the spec header) [w3capi_vocab-ssn_latest.json, spec_ssn.html].
- Namespaces: `http://www.w3.org/ns/sosa/` and `http://www.w3.org/ns/ssn/`. Both fetched with `Accept: text/turtle`
  (301 to https, then 200 `text/turtle`) [ns_sosa.ttl, ns_ssn.ttl].
- Licence: `dcterms:license` in the ontology files is W3C document+software licence and OGC Software licence.
- Example terms parsed from the fetched Turtle and found with labels: `sosa:Observation`, `sosa:ObservableProperty`,
  `sosa:FeatureOfInterest`, `sosa:hasSimpleResult`, `sosa:Sensor`, `sosa:phenomenonTime`.
- Recommendation: **use.** Observations of PM2.5, wind, etc. as `sosa:Observation`.

## 2. CF Standard Name Table (CF Conventions)
- Body: CF Conventions community (cf-convention GitHub org). The table is hosted by CEDA; the XML header gives
  institution "Centre for Environmental Data Analysis" and contact support@ceda.ac.uk. NOT VERIFIED: the contract's
  claim that WMO/CMIP/ECMWF use it. I grepped the CF conventions HTML for those words and found nothing, so do not
  print that claim in the UI without a citation.
- **Current table: version 95, first published and last modified 2026-09-16** (`<version_number>95</version_number>`,
  `CF-StandardNameTable-95`; 5097 entries and 600 aliases) [cf-standard-name-table.xml, 4.5 MB, HTTP `last-modified` 2026-10-13].
  Source: https://cfconventions.org/Data/cf-standard-names/current/src/cf-standard-name-table.xml
- CF Conventions document: **1.13, 17 December 2025** (GitHub release `v1.13.0` published 2025-12-17; a 1.14-draft exists)
  [cf_gh_release.json, cf_home.html].
- Licence: the cfconventions.org footer says "open source in line with the Creative Commons Zero CC0 Deed"
  (site statement; I did not find a licence statement specific to the name table).
- IRIs: CF itself publishes names, not IRIs. The NERC Vocabulary Server serves each name as
  `http://vocab.nerc.ac.uk/standard_name/<name>/` (RDF+XML returned, `skos:prefLabel`, `owl:deprecated false`);
  11 of the IRIs we use were fetched and returned 200 [nerc_wind_speed.rdf]. Record the table version (95) with every use.
- Example names verified in the XML with canonical units: `atmosphere_boundary_layer_thickness` (m),
  `wind_speed` (m s-1), `relative_humidity` (1), `air_temperature` (K), `precipitation_flux` (kg m-2 s-1),
  `precipitation_amount` (kg m-2), `surface_air_pressure` (Pa), `visibility_in_air` (m),
  `atmosphere_optical_thickness_due_to_ambient_aerosol_particles` (1),
  `mass_concentration_of_pm2p5_ambient_aerosol_particles_in_air` (kg m-3), and the PM10, O3, NO2, SO2, CO equivalents.
- Not in CF: temperature inversion, dust storm as a phenomenon, brick kiln, any "smog" name. Note: no CF name has
  "aerosol optical depth"; the CF term is "optical thickness".
- Recommendation: **use** for every measured variable.

## 3. ENVO (OBO Foundry)
- Body: Environment Ontology consortium; OBO Foundry registry contact Pier Luigi Buttigieg; status "active"
  [obofoundry_registry.jsonld]. Repo https://github.com/EnvironmentOntology/envo.
- **Version 2026-10-23** (OLS4 `version`, versionIri `.../envo/releases/2026-10-23/envo.owl`), 7073 terms [ols_ont_envo.json].
- Licence: **CC0 1.0** (OBO registry).
- Namespace: `http://purl.obolibrary.org/obo/ENVO_` ; `http://purl.obolibrary.org/obo/ENVO_01000842` returns 303 then
  200 at OLS4.
- Terms that resolve (OLS4 search): `ENVO_01000842` smog ("a fog which is intermixed with smoke or other combustion
  products"), `ENVO_01001402` haze, `ENVO_01000844` fog, `ENVO_01000787` wildfire, `ENVO_01000791` forest fire,
  `ENVO_00010505` aerosol, `ENVO_01000415` fine respirable suspended particulate matter (synonym PM2.5),
  `ENVO_01000405` respirable suspended particulate matter (synonym PM10), `ENVO_01000323` atmospheric boundary layer,
  `ENVO_01000838` smoke, `ENVO_00002008` dust, `ENVO_02500037` air pollution, `ENVO_01000537` atmospheric ozone,
  `ENVO_01000839` combustion process, `ENVO_03000122` planned burn.
- Caveat: ENVO defines PM2.5 and PM10 as "composed primarily of **solid** particles" of 2.5 / 10 micrometres or less.
  Regulatory PM includes liquid droplets, so we map as `close`, not `exact`.
- Absent (searched, no result): biomass burning, crop residue / stubble burning, brick kiln (only `ENVO_01000501`
  burnt brick, a product), temperature inversion, dust storm, black carbon, visibility, aerosol optical depth.
- Recommendation: **use.** It is the right home for smog, haze, fog and the PM size classes.

## 4. ChEBI (EMBL-EBI / OBO Foundry)
- Body: EMBL-EBI; OBO registry contact Adnan Malik; status active. **Release 256** (OLS4), 238,150 terms.
- Licence: **CC BY 4.0** (OBO registry). Note this is not CC0, so attribution is required (matches the contract rule
  to credit the source ontology in the UI).
- `http://purl.obolibrary.org/obo/chebi.owl` redirects 302 to `ftp.ebi.ac.uk/.../chebi.owl`, 200.
- Terms that resolve: `CHEBI_25812` ozone, `CHEBI_33101` nitrogen dioxide, `CHEBI_18422` sulfur dioxide,
  `CHEBI_17245` carbon monoxide, `CHEBI_33415` elemental carbon.
- Gap: no ChEBI class for "black carbon" or generic "particulate matter" (searches returned unrelated compounds;
  `CHEBI_82297` carbon black is an industrial pigment, not the same thing).
- Recommendation: **use for the four gases only.**

## 5. RO, Relation Ontology (OBO Foundry)
- Body: OBO Relations community, contact Chris Mungall, active. **Version 2026-09-04** [ols_ont_ro.json]. Licence **CC0 1.0**.
- The IDs and current labels, from OLS4 (all non-obsolete):

| Relation | IRI | Current label |
|---|---|---|
| causal, unsigned | `http://purl.obolibrary.org/obo/RO_0002411` | causally upstream of |
| causal, increases | `.../RO_0002304` | causally upstream of, positive effect |
| causal, decreases | `.../RO_0002305` | causally upstream of, negative effect |
| influence, any sign | `.../RO_0002566` | causally influences |
| indirect | `.../RO_0012011` | indirectly causally upstream of |
| immediate | `.../RO_0002412` | immediately causally upstream of |
| input to | `.../RO_0002413` | provides input for |

- Caveat to settle in design: RO_0002411 and its positive/negative children are defined between **processes**
  ("p is causally upstream of q iff p is causally related to q, the end of p precedes the end of q"), whereas
  RO_0002566 `causally influences` relates entities or characteristics ("the entity or characteristic A ... B"). Our
  nodes are variables and conditions (PM2.5, wind speed), so **`causally influences` is the safer default for an
  unsigned edge**, with the positive/negative effect relations used as `skos:closeMatch`/documented usage, or the
  edge reified with a `smog:` sign property. Decide in `docs/decisions/`; do not guess.
- Recommendation: **use** (the four above plus `provides input for`).

## 6. ECO, Evidence and Conclusion Ontology (OBO Foundry)
- Body: ECO consortium; OBO registry contact Michelle Giglio; active. **Release 2026-07-10** (versionIri; OLS `version` field is empty), 3358 terms. Licence **CC0 1.0**.
- Resolves: `ECO_0000204` author statement, `ECO_0006185` author inference, `ECO_0000361` inferential evidence,
  `ECO_0000362` computational inference, `ECO_0007672` computational evidence, `ECO_0006151` documented statement
  evidence, `ECO_0000006` experimental evidence, `ECO_0000000` evidence.
- ECO is biology-centred (assay, sequence, structure). Searches for "observational", "epidemiological", "statistical",
  "meta-analysis", "review article", "mathematical model" returned only biology-specific or unrelated classes.
  So: author statement = exact; computational model = broad (`computational evidence`); statistical inference =
  broad (`inferential evidence`); observational study and review = **gaps** (need `smog:` classes under
  `ECO_0000000` / `ECO_0006151`).
- Recommendation: **use partially.** Keep ECO as the parent for the evidence-type taxonomy, add `smog:` subclasses.

## 7. PROV-O (W3C)
- W3C Recommendation **30 April 2013** (Provenance WG) [spec_prov.html, w3capi_prov-o_latest.json]. Licence: W3C
  document and software licence (spec states it).
- Namespace `http://www.w3.org/ns/prov#` returns 200 `text/turtle` (1664 triples parsed) [ns_prov.ttl].
- Verified terms: `prov:Entity`, `prov:Activity`, `prov:wasDerivedFrom`, `prov:wasGeneratedBy`.
- Recommendation: **use.**

## 8. OWL-Time (W3C + OGC)
- W3C Recommendation **"Time Ontology in OWL", 2017-10-19** (OGC 16-071r3). A newer **Candidate Recommendation
  Draft 2022-11-15** exists and is what `https://www.w3.org/TR/owl-time/` now shows; the namespace is unchanged
  [w3capi_owl-time_versions.json]. The ontology file itself carries `dct:license` CC BY 4.0 and `dct:modified 2017-04-06`.
- Namespace `http://www.w3.org/2006/time#` returns 200 `text/turtle` (1296 triples) [ns_time.ttl].
- Verified terms: `time:Interval`, `time:Instant`, `time:Duration`, `time:hasDuration`, `time:numericDuration`,
  `time:unitDay`, `time:inXSDDateTimeStamp`.
- Recommendation: **use** the 2017 Recommendation terms, and cite the REC (not the draft) as the version.

## 9. GeoSPARQL (OGC)
- OGC Standard **GeoSPARQL 1.1, doc 22-047r1** (1.0 was 11-052r4); OGC page says "actively maintained" [ogc_geosparql_page.html].
- Namespace `http://www.opengis.net/ont/geosparql#` returns 303 then 200 at defs.opengis.net; ontology
  `owl:versionInfo` "1.1.1 - 2026-02 - minor metadata changes", licence https://www.ogc.org/license [ns_geo.ttl].
- Verified terms: `geo:Feature`, `geo:Geometry`, `geo:hasGeometry`, `geo:asWKT`, `geo:wktLiteral`, `geo:sfWithin`.
- Recommendation: **use.**

## 10. GeoNames and geoBoundaries (checked briefly)
- GeoNames ontology **v3.3, 2022-01-30**, CC BY 3.0, `https://www.geonames.org/ontology/ontology_v3.3.rdf` 200.
  Feature IRI example `https://sws.geonames.org/1172451/` redirects to the Lahore page.
- geoBoundaries API (`gbOpen/PAK/ADM1`) 200: Pakistan, boundaryYearRepresented 2019, build date Dec 12 2023,
  licence "Public Domain" [geob_pak_adm1.json]. (The maintainers are William & Mary geoLab; I did not fetch that
  statement, treat the body name as NOT VERIFIED.)
- Recommendation: **use** (GeoNames for ids/names, geoBoundaries for polygons). Remember the CHIP rule about
  cross-province name traps: key on ids, not names.

## 11. QUDT and UCUM
- Body: QUDT.org. GitHub `qudt/qudt-public-repo`: licence **CC-BY-4.0**, last push 2026-10-31, latest release
  **v3.5.3 (2026-10-20)** [qudt_repo.json, qudt_releases.json].
- All 13 unit IRIs we need fetched as `text/turtle`, 200, with real unit content, and carry `qudt:ucumCode`:
  `unit:MicroGM-PER-M3` (ug.m-3), `NanoGM-PER-M3` (ng.m-3), `PPB` ([ppb]), `PPM` ([ppm]), `M-PER-SEC` (m.s-1),
  `DEG_C` (Cel), `K` (K), `HectoPA` (hPa), `PERCENT` (%), `KiloM` (km), `MilliM` (mm), `DAY` (d), `UNITLESS`
  (no UCUM code in the record). Base `https://qudt.org/vocab/unit/` [q_*.ttl].
- UCUM: Regenstrief Institute, https://ucum.org/ returns 200 (copyright line "1999-2026 Regenstrief Institute"). Version number not extracted.
- Caveat: the files declare the prefix as `http://qudt.org/vocab/unit/` while we fetched `https://qudt.org/vocab/unit/`; both
  forms resolve. Pick one form (we use https in term_map.csv) and keep it everywhere.
- Recommendation: **use.** Store the UCUM string as the column unit (`ug.m-3`); QUDT IRI for RDF.

## 12. SWEET (ESIP)
- Body: ESIP (Earth Science Information Partners), repo `ESIPFed/sweet`. Originally NASA JPL (not re-verified here).
- **Maintenance status: thin.** Latest GitHub release **v3.5.0, 2022-07-14**; the last commit was **2024-07-25**
  (a logo link fix); before that 2023-08. 75 open issues. The `sweetAll.ttl` header says `owl:versionInfo "3.6.0"`
  but there is no 3.6.0 release. Repo licence field says NOASSERTION, so we have not confirmed the licence.
  `http://sweetontology.net/` redirects to the GitHub README; `https://w3id.org/sweet` is a 404.
- Content is rich where ENVO is empty. Verified in the downloaded source (226 modules) [sweet_src/]:
  `matrAerosol/BlackCarbon`, `PM1`, `PM10`, `PM2point5`, `Soot`, `Smoke`, `FugitiveDust`; `phenAtmoFog/Smog` and
  `Haze` (both subclasses of `Fog`); `phenFluidInstability/Inversion`, `phenAtmo/GroundInversion`,
  `phenAtmo/CappingInversion`; `phenAtmoWind/DustStorm`; `phenReaction/Wildfire`; `phenEnvirImpact/AirPollution`;
  `realmAtmoBoundaryLayer/AtmosphericBoundaryLayer`; `humanCommerce/FossilFuelBurning`. No class for biomass burning,
  crop residue burning, brick kiln or temperature inversion by that name.
- Recommendation: **use partially, fallback only.** Prefer ENVO/CF/ChEBI; take a SWEET term only where those have none
  (black carbon, inversion, dust storm). Pin the commit hash when we copy any IRI list, and log the licence question in
  `docs/decisions/OPEN.md` before shipping.

## 13. SPAR: FaBiO, CiTO, and DCTerms
- Body: SPAR Ontologies (Silvio Peroni, David Shotton), repo `sparontologies`. **FaBiO v2.3.2** (released 2026-11-02,
  ontology `owl:versionInfo "2.3.2"`, versionIRI `.../fabio/2026-10-05`); **CiTO v2.9.1** (released 2026-11-02, versionIRI
  `.../cito/2026-10-05`). Licence **CC BY 4.0** (repo and ontology `dcterms:license`) [spar_fabio.ttl, spar_cito.ttl].
- Namespaces `http://purl.org/spar/fabio/` and `/cito/` resolve (200 `text/turtle`).
- Verified: `fabio:ScholarlyWork`, `fabio:JournalArticle`, `fabio:ReviewArticle`, `cito:supports`,
  `cito:disagreesWith`, `cito:usesDataFrom`, `cito:citesAsDataSource`, `cito:agreesWith`, `cito:confirms`.
- DCTerms: `http://purl.org/dc/terms/` returns 200 Turtle (DCMI; terms modified up to 2012-06-14 in the fetched file). Maintained by DCMI.
- Recommendation: **use.** CiTO gives the "this paper supports/disagrees with that paper" layer; keep it for citation links, not for
  causal edges.

## 14. schema.org NewsArticle and IPTC Media Topics
- schema.org: **release 30.1, published 2026-09-15** (GitHub `v30.1`; releases page lists 30.1 as 2026-09-16)
  [schema_releases.html]. `https://schema.org/NewsArticle` 200, subclass of `Article` then `CreativeWork`. Licence for the
  vocabulary: **CC BY-SA 3.0** (terms page). Governance: schema.org community group at W3C. (The contract says "W3C CG";
  I did not fetch a page that states that, so treat the sponsor detail as NOT VERIFIED.)
- IPTC Media Topics: scheme `http://cv.iptc.org/newscodes/mediatopic/`, **released 2026-09-30**, 1394 concepts, licence
  **CC BY 4.0**, copyright holder IPTC [iptc_mt.json]. A concept IRI fetched with `Accept: text/turtle` returns 200 [iptc_20000425.ttl].
  Concepts for smog (verified in the full JSON):

| Topic | IRI | Broader |
|---|---|---|
| air pollution | `http://cv.iptc.org/newscodes/mediatopic/20000425` | environmental pollution |
| environmental pollution | `.../20000424` | environment (06000000) |
| wildfire | `.../20001202` | fire (20000150), then disaster (20000148) |
| fire | `.../20000150` | disaster; "for wildfires, use wildfire" |
| climate change | `.../20000418` | environment |
| weather phenomena | `.../20001129` | weather (17000000) |
| agriculture | `.../20000210` | |

- **There is no smog or haze topic.** I searched every concept's labels, definitions and alt-labels for smog, haze,
  smoke, air quality and burning: no hit. Smog stories map to `air pollution`; the finer smog/haze distinction is a news
  classifier job, not an IPTC one.
- Recommendation: **use** both.

## 15. Nanopublication pattern
- Spec: "Nanopublication Guidelines", **Working Draft 2013-12-15** (Groth, Gibson, Velterop); it is an informal community
  draft, **not** a W3C or ISO standard. nanopub.net documentation is current (page updated 2026-11-03).
  The guidelines page carries a CC BY-SA 3.0 notice.
- Schema: `http://www.nanopub.org/nschema#` defines `np:Nanopublication`, `np:Assertion`, `np:Provenance`,
  `np:PublicationInfo`, `np:hasAssertion`, `np:hasProvenance`, `np:hasPublicationInfo`. **The namespace host
  `www.nanopub.org` no longer resolves in DNS** (curl error 6). The schema is served at `https://nanopub.net/nschema`
  (200) and `http://purl.org/nanopub/nschema` (redirects to purl.archive.org) [np_nschema.trig]. The IRI stays valid as an
  identifier, but it is not dereferenceable at its own address; cite the nanopub.net copy in `dcterms:source`.
- Recommendation: **use the pattern** (assertion / provenance / publication-info named graphs, matching our
  named-graph-per-source rule) and say honestly that it is a community specification, not a standards-body one.

## 16. Intensity-class standards (numbers)

### WHO Global Air Quality Guidelines 2021
Source: WHO, "WHO global air quality guidelines: particulate matter (PM2.5 and PM10), ozone, nitrogen dioxide, sulfur
dioxide and carbon monoxide", Geneva 2021, ISBN 9789240034228, **Table 0.1**
(https://iris.who.int/handle/10665/345329 ; PDF `iris.who.int/bitstreams/551b515e-2a32-4e1a-a58c-cdaecd395b19/download`)
[who_aqg2021.pdf, who_aqg2021.txt]. Licence CC BY-NC-SA 3.0 IGO (cite, do not redistribute the PDF).

| Pollutant | Averaging | IT-1 | IT-2 | IT-3 | IT-4 | AQG level |
|---|---|---|---|---|---|---|
| PM2.5 ug/m3 | annual | 35 | 25 | 15 | 10 | **5** |
| PM2.5 ug/m3 | 24-hour (99th pct) | 75 | 50 | 37.5 | 25 | **15** |
| PM10 ug/m3 | annual | 70 | 50 | 30 | 20 | 15 |
| PM10 ug/m3 | 24-hour | 150 | 100 | 75 | 50 | 45 |
| O3 ug/m3 | peak season | 100 | 70 | | | 60 |
| O3 ug/m3 | 8-hour | 160 | 120 | | | 100 |
| NO2 ug/m3 | annual | 40 | 30 | 20 | | 10 |
| NO2 ug/m3 | 24-hour | 120 | 50 | | | 25 |
| SO2 ug/m3 | 24-hour | 125 | 50 | | | 40 |
| CO mg/m3 | 24-hour | 7 | | | | 4 |

Footnote: 24-hour values are the 99th percentile (3 to 4 exceedance days per year). Table 0.2 keeps the older short-term
values: NO2 1-hour 200, SO2 10-minute 500, CO 8-hour 10 / 1-hour 35 / 15-minute 100. WHO states there is not yet enough
data for AQG levels for black carbon, ultrafine particles and sand/dust storms (good practice statements only).

### US EPA AQI, PM2.5 24-hour breakpoints (2024 revision)
Source: 40 CFR Part 58 **Appendix G, Table 2** via eCFR (https://www.ecfr.gov/current/title-40/part-58/appendix-Appendix%20G%20to%20Part%2058).
eCFR version history shows the amendment dated **2024-05-06**. Raw: [ecfr_appG.html, ecfr_appG_2024-05-01.html].

| Category | AQI | PM2.5 ug/m3 (from 2024-05-06) | PM2.5 ug/m3 (before, eCFR 2024-05-01) |
|---|---|---|---|
| Good | 0-50 | 0.0-9.0 | 0.0-12.0 |
| Moderate | 51-100 | 9.1-35.4 | 12.1-35.4 |
| Unhealthy for Sensitive Groups | 101-150 | 35.5-55.4 | 35.5-55.4 |
| Unhealthy | 151-200 | 55.5-125.4 | 55.5-150.4 |
| Very Unhealthy | 201-300 | 125.5-225.4 | 150.5-250.4 |
| Hazardous | 301+ | 225.5+ | 250.5+ (not read directly in the cached text) |

Hazardous is open-ended; the AQI value of 500 corresponds to PM2.5 **325.4**. The revision changed Good, Unhealthy, Very Unhealthy and Hazardous
lower bounds; Moderate and USG are unchanged. **Trap for the data layer:** AirNow, Purple Air and most historical AQI series
(including US Embassy Lahore data) pre-2024 use the old table. Store the PM2.5 concentration, never only the AQI, and record
which table version produced any AQI.

### Pakistan NEQS ambient air
Source: S.R.O. 1062(I)/2010, Ministry of Environment, dated 18 Oct 2010, Gazette of Pakistan Extraordinary 26 Nov 2010, Part II,
p. 3206 (read from a scan) [neqs_sro2010.pdf, neqs_sro-2.png]. URL: https://environment.gov.pk/SiteImage/Misc/files/Rules/SRO2010NEQSAirWaterNoise.pdf
(the `www.` host serves a certificate that does not match, so use the bare host).

| Pollutant | Averaging | Effective 1 Jul 2010 | **Effective 1 Jan 2013** |
|---|---|---|---|
| PM2.5 ug/m3 | annual | 25 | **15** |
| PM2.5 ug/m3 | 24-hour | 40 | **35** |
| PM2.5 ug/m3 | 1-hour | 25 | 15 |
| PM10 ug/m3 | annual | 200 | 120 |
| PM10 ug/m3 | 24-hour | 250 | 150 |
| SO2 ug/m3 | annual / 24-hour | 80 / 120 | 80 / 120 |
| NO2 ug/m3 | annual / 24-hour | 40 / 80 | 40 / 80 |
| O3 ug/m3 | 1-hour | 180 | 130 |
| CO | 8-hour / 1-hour | 5 / 10 mg/m3 | 5 / 10 mg/m3 |

Footnote: 24-hour/8-hour values must be met 98% of the time in a year; 2% of the time they may be exceeded, but not on two consecutive days.
Corroboration: the Punjab Environmental Quality Standards for Ambient Air (Punjab Gazette Extraordinary 15 Aug 2016,
Notification SO(G)/EPD/7-26/2013 of 5 Aug 2016) list PM2.5 annual **15** and 24-hour **35** [peqs_ambient.pdf, peqs_p-2.png].
Note a discrepancy: a draft notice on mocc.gov.pk (Pak-EPA) says the stricter column starts 1 Jan **2012**; the gazetted SRO says 1 Jan **2013**.
Use the gazette. Comparison (from the tables above): the 2013 NEQS 24-hour PM2.5 limit of 35 sits below WHO 2021 interim target 3 (37.5) only by 2.5, so it is stricter than IT-3 (37.5) and more than twice the 2021 AQG of 15.

---

## Gaps needing local extension (`smog:` namespace, https://smog-kg.local/ns/)

Each needs `rdfs:subClassOf` (or `skos:closeMatch`) to the closest external term and a `dcterms:source`.

| `smog:` term | Closest external parent | Why external vocabularies do not cover it |
|---|---|---|
| `smog:BiomassBurning` | `envo:ENVO_01000839` combustion process | no biomass-burning process class in ENVO, ChEBI or SWEET |
| `smog:CropResidueBurning` | `smog:BiomassBurning` (and `envo:ENVO_03000122` planned burn) | ENVO "planned burn" is ecosystem management; no stubble/agricultural burning class anywhere |
| `smog:BrickKilnEmission` (or `smog:BrickKiln`) | `envo:ENVO_01000536` factory | ENVO has only "burnt brick" (a product); confirmed absent |
| `smog:TemperatureInversion` | `sweet:phenFluidInstability/Inversion` (fallback), else `envo:ENVO_01000267` atmosphere | ENVO has no inversion class; SWEET has Inversion, GroundInversion, CappingInversion |
| `smog:DustStorm` | `sweet:phenAtmoWind/DustStorm`, parent `envo:ENVO_00002008` dust | no ENVO class |
| `smog:BlackCarbon` | `chebi:CHEBI_33415` elemental carbon | no atmospheric black-carbon class in ENVO/ChEBI; SWEET `matrAerosol/BlackCarbon` exists |
| `smog:AerosolOpticalDepth` (only if a node label is needed) | CF `atmosphere_optical_thickness_due_to_ambient_aerosol_particles` | CF has the quantity; "AOD" is a local label, add as `skos:altLabel` instead of a new class |
| `smog:ObservationalStudy` | `eco:ECO_0000000` evidence | ECO observation classes are assay specific |
| `smog:StatisticalInference` | `eco:ECO_0000361` inferential evidence | no statistical class |
| `smog:ReviewOrMetaAnalysis` | `eco:ECO_0006151` documented statement evidence | no review/meta-analysis class (pair with `fabio:ReviewArticle` for the document type) |
| `smog:SmogIntensityClass` (+ members) | none (our scheme) | standards (WHO/EPA/NEQS) are numeric tables, not vocabularies; each member cites section 16 |
| `smog:causalSign` (property) | `ro:RO_0002566` causally influences | RO sign relations are process-to-process; a plain signed property on a reified edge may be cleaner. Design choice: log in `docs/decisions/` |
| `smog:newsTopicSmog` mapping | `iptc:20000425` air pollution (broader) | IPTC has no smog or haze topic |

Not gaps (covered): smog, haze, fog, wildfire, aerosol, PM2.5, PM10, ozone, NO2, SO2, CO, atmospheric boundary layer,
all CF meteorological variables, visibility, AOD (as CF optical thickness), units.

## Open points to carry to the orchestrator
1. ENVO PM2.5/PM10 are "solid particles" only (see section 3); decide whether `close` is acceptable or a `smog:` class is wanted.
2. RO relation domain/range: process-to-process vs entity-to-entity (section 5).
3. SWEET licence is unconfirmed (GitHub says NOASSERTION) and the project is barely maintained (section 12).
4. EPA AQI table changed 2024-05-06; every stored AQI needs its table version (section 16).
5. The "used by WMO, CMIP, ECMWF" claim for CF is unverified (section 2).
6. Mapping check script lives in the session scratchpad, not in the repo, because this task could only write inside `ontology/` and `docs/progress/`. A copy should go into `tests/` by the orchestrator.
