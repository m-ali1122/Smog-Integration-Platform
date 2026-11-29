STATUS: DONE (2026-11-04)

DONE:
- Verified live (raw responses in ontology/cache/, 187 files, 36 MB incl. SWEET sources and PDFs): SOSA/SSN, CF table v95, ENVO 2026-10-23,
  ChEBI 256, RO 2026-09-04, ECO 2026-07-10, PROV-O, OWL-Time, GeoSPARQL 1.1, GeoNames, geoBoundaries, QUDT v3.5.3, SWEET,
  FaBiO 2.3.2, CiTO 2.9.1, DCTerms, schema.org 30.1, IPTC Media Topics 2026-09-30, nanopub guidelines.
- Standards numbers: WHO AQG 2021 Table 0.1, US EPA AQI Appendix G (2024 and pre-2024), Pakistan NEQS S.R.O. 1062(I)/2010 + Punjab PEQS 2016.
- ontology/term_map.csv: 91 rows (+ `note` column, documented in SOURCES.md). 57 IRIs machine-checked against cached lookups; check fires on a fake IRI.
- ontology/SOURCES.md written: one section per candidate, recommendation, gap list with closest parent.

NEXT (for orchestrator):
- Decide RO relation usage (process vs entity domain), ENVO PM close-vs-exact, SWEET licence. Log in docs/decisions/.
- Move the term_map check script into tests/ (it is in the session scratchpad: chk.py).

ISSUES:
- CF "used by WMO/CMIP/ECMWF" not verified.
- SWEET licence unconfirmed; thinly maintained (last release 2022-07, last commit 2024-07).
- ECO is biology-centred; observational/statistical/review evidence types are gaps.
- environment.gov.pk www host has a TLS name mismatch; used the bare host. I refused to disable TLS checks.
- www.nanopub.org does not resolve in DNS; schema served from nanopub.net/nschema.

COUNTS: candidates 16 verified, 0 dropped, 3 partial (ECO, SWEET fallback, nanopub as pattern); 13 gap terms.
