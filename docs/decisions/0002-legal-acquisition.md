# 0002 — Acquire papers through legal channels only
Date: 2026-11-04. Status: accepted.

**Context.** The user asked to "just get them" whether paywalled or not.
**Options.** (a) shadow libraries: rejected (copyright infringement; also taints a research product meant for investors and universities); (b) OA + repositories + accepted manuscripts + official TDM APIs, with a request list for the rest (chosen).
**Decision.** (b). Paywalled papers go to `corpus/paywalled_request_list.csv` (DOI, title, publisher, score), so they can be pulled through university library access or Elsevier/Springer TDM API keys (`ELSEVIER_API_KEY`, `SPRINGER_API_KEY`, which work best from the university network or IP range).
**Consequences.** Some top-ranked papers may initially have metadata and abstract only. Extraction can still use abstracts, flagged `text_level=abstract`.

**Amendment 2026-11-04.** The user asked to also use free paper-sharing sites. Added legal free-copy sources: BASE, EarthArXiv, ESS Open Archive, Zenodo, HAL, OA aggregators, and repository citation_pdf_url. Shadow libraries remain excluded. ResearchGate, Academia.edu and Google Scholar are not scraped (terms of service and captchas); paywalled rows instead get a manual-lookup hint so a person can request author copies. Biggest open lever: **HEC National Digital Library** (Pakistani university access to ScienceDirect, SpringerLink, Wiley etc. from a campus IP).
