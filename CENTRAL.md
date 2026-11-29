# Smog-KG — CENTRAL contract (every agent reads this first, every time)

A **causal, weighted, verifiable knowledge graph** of climate and environmental drivers of smog, built only from
credible research papers and real data. It serves probabilistic smog forecasts (e.g. "chance and intensity of
hazardous smog in Lahore") at three horizons: **3–5 days, 7–10 days and 10–15 days**. Scope is global, with
Pakistan as the place where it is applied and tested in depth.

This file is the top of a hierarchy. Each folder has its own `CONTRACT.md`. **A folder contract may add rules but
may never contradict this file.** When they conflict, this file wins, and you log the conflict in
`docs/decisions/OPEN.md`. Do not resolve it silently.

---

## 1. The non-negotiables

1. **Nothing is assumed.** Every causal link, lag, threshold, variable choice, intensity class and weighting
   constant must cite its origin: a paper (DOI + page + verbatim quote), a standard (WHO AQG 2021, US EPA AQI,
   Pakistan NEQS, CF conventions…) or a dataset (URL + version + row). A number with no `source` is a bug.
   If no source exists, the value is a **design choice**. It must be named as one and logged in `docs/decisions/`
   with the options we weighed.
2. **Everything is traceable.** Every node, edge, weight and forecast input can be clicked back to where it came
   from: PDF page + quote, dataset row, news article URL, or the decision record that set it. Same standard as
   CHIP_pitch / the dengue KG `dkg-trace`.
3. **Credible external ontologies only** (W3C, OGC, OBO Foundry, CF/WMO, IPTC…; see `ontology/CONTRACT.md`).
   CHIP, NAaaS and this project are **not** valid ontology authorities. We may add a thin local extension
   (`smog:` namespace) only for terms that no credible ontology has, and each local term must state the closest
   external term it extends.
4. **Don't reinvent the wheel.** Before writing a module, check `docs/REUSE.md` (code inside CHIP_pitch,
   CHIP_full, Dengue-only_knowledge-graph, NAaaS, and established open-source libraries). Copy reused code into
   `vendor/<origin>/` with an `ORIGIN.md` (source path or URL, commit/date, licence, what was patched).
   **Never modify or import code in place from the sibling projects.** They are read-only to us.
5. **Honest outputs.** Forecasts are probabilities with uncertainty that grows with horizon. Data-discovered
   causal links are called *data-supported*, never *proven*. News is a weak signal until corroborated.
   Never hide a weakness behind UI wording.
6. **Legal acquisition only.** Papers come from open-access copies (publisher OA, PMC/Europe PMC, arXiv,
   institutional repositories, author-posted versions found via OpenAlex/Semantic Scholar/CORE) or official
   publisher TDM APIs with the user's keys. **No shadow libraries (Sci-Hub, LibGen, Anna's Archive etc.).**
   Papers we can't get go to `corpus/paywalled_request_list.csv` for the user's library access.

## 2. Folder map and ownership

| Folder | Purpose | Contract |
|---|---|---|
| `corpus/` | phase 1: discover, score, acquire papers; PDFs + extracted text | `corpus/CONTRACT.md` |
| `ontology/` | which external ontologies we use, mappings, local extension | `ontology/CONTRACT.md` |
| `extraction/` | claims (cause → effect, lag, magnitude, region) pulled from paper text with verbatim quotes | `extraction/CONTRACT.md` |
| `kg/` | RDF build (pyoxigraph), named graph per source, provenance, integrity checks | `kg/CONTRACT.md` |
| `causal/` | literature rule-based chains + data-discovered chains (PCMCI+), and their weights | `causal/CONTRACT.md` |
| `data/` | ground truth (PM2.5/AQI), weather, satellite, fire, calendars: raw → cache → derived | `data/CONTRACT.md` |
| `news/` | news ingestion, filtering, entity/event resolution, corroboration weighting | `news/CONTRACT.md` |
| `forecast/` | probabilistic smog forecast models per horizon | `forecast/CONTRACT.md` |
| `benchmarks/` | ablations: which source group contributes how much | `benchmarks/CONTRACT.md` |
| `app/` | platform: FastAPI backend (port 8810) + React frontend (3D pitch + KG explorer) | `app/CONTRACT.md` |
| `lib/` | shared Python helpers (http cache, ids, provenance records, logging) | this file §4 |
| `scripts/` | numbered, idempotent entry points (`NN_name.py`) | this file §4 |
| `vendor/` | copied third-party / sibling-project code with ORIGIN.md | this file §1.4 |
| `docs/` | `REUSE.md`, `ROADMAP.md`, `decisions/`, `progress/`, `CHANGELOG.md` | this file §5–6 |

## 3. Environment

- Python: `/home/usaid/Desktop/Smog-KG/.venv/bin/python` (3.12). Install with `.venv/bin/pip install X` and
  **add it to `requirements.txt` with the version pinned** in the same change.
- Disk is tight (~50 GB free on the whole machine). Never copy big stores. Symlink read-only and log the
  symlink in the folder contract. Raw downloads > 1 GB need a line in `docs/decisions/` first.
- Network: be polite. Use a generic User-Agent `smog-kg-research/0.1`. **Never send the user's email to any
  service** unless a decision record shows the user explicitly approved it. Respect rate limits; back off on
  429/503.
- Ports: when there is a server, it uses **8810** (8800 = CHIP_pitch, 8900 = morning-paper).

## 4. Coding style

- Python 3.12, type hints on public functions, `pathlib`, f-strings. No notebooks as source of truth.
- Scripts in `scripts/` are numbered by pipeline order (`10_harvest_openalex.py`, `20_fetch_pdfs.py`…), runnable
  as `.venv/bin/python scripts/NN_x.py`, with `--help`, and:
  - **idempotent**: re-running does no duplicate work and gives the same output;
  - **resumable**: all network results are cached on disk under the owning folder's `raw/` or `cache/`, keyed
    by a stable hash; a crash costs one rerun;
  - **incremental**: write results as you go (JSONL append, or per-item files), never only at the end;
  - **deterministic**: sort outputs, fix random seeds, record library versions.
- Paths come from `lib/paths.py` (single source of truth). No hard-coded absolute paths elsewhere.
- IDs: papers = OpenAlex work id (`W…`), with DOI kept alongside (lower-cased, no `https://doi.org/`).
  Other ids are lowercase slugs or content hashes. Never reuse an id for a different thing.
- Tables: Parquet for derived data, CSV only for small human-reviewed lists. UTF-8, ISO dates, SI/UCUM units in
  column names (`pm25_ugm3`, `blh_m`, `wind10m_ms`).
- Every derived row carries a provenance column (`source_id` / `obs_iri` / `doi+page`) so it traces back.
- Tests: `tests/test_<module>.py` with pytest. **Every validator or integrity check must have a test that feeds
  it a known-bad record and shows that it fires.** A check that reports 0 violations proves nothing until then.
- PDF text: print `repr()` of suspicious strings before concluding something is missing. Invisible control
  characters are common. Numbers with minus signs and ranges ("1–3", "−0.4") must survive parsing.
- No silent `except: pass`. Log, count and report failures. Final summaries state counts of
  ok / skipped / failed, with reasons.

## 5. How agents work (multi-agent rules)

1. **Read order** at the start of every task: `CENTRAL.md` → the folder's `CONTRACT.md` → `docs/REUSE.md` →
   your progress file `docs/progress/<task>.md` if it exists (you may be resuming).
2. **Stay in your folder.** Write only inside the folder(s) your brief names, plus your own progress file and
   new decision records. Reading anything is fine. To change another folder's contract or interface, write a
   proposal in `docs/decisions/OPEN.md`. The orchestrator decides.
3. **Progress file** `docs/progress/<task>.md`, updated at least every major step:
   `STATUS: IN_PROGRESS|DONE|BLOCKED`, `DONE:` list, `NEXT:` list, `ISSUES:` list, counts. If you are killed
   mid-run, the next agent resumes from this file plus the files on disk.
4. **Interfaces are contracts.** File names, columns and API shapes declared in a folder `CONTRACT.md` are
   binding. Producers must not rename or drop columns. Adding a column is allowed if documented in the same
   change.
5. **Final report** to the orchestrator: what exists on disk (paths + counts), what was verified and how,
   what failed, and any open decisions. Claims must be checkable against the filesystem.

## 6. Rules for changing the project (adding, removing, iterating)

**Think twice. Weigh options. Write it down.**

- **Adding** a data source, model, ontology, dependency, predicate or weighting rule needs a decision record
  `docs/decisions/NNNN-short-title.md` with: Context, Options considered (at least 2, incl. "do nothing"),
  Evidence (citations), Decision, Consequences, How to undo. Small internal helpers don't need one.
- **Removing** anything (a source, papers, an edge type, a column, a file others consume) needs a decision
  record **and** a check that nothing downstream consumes it (`grep` the repo + check the contracts).
  Never delete raw downloads or caches to "clean up". Move them to `_trash/<date>/` and log it. Only the user
  or the orchestrator empties `_trash/`.
- **Changing** a scoring weight, threshold or rule: record old value → new value, why, and the effect on
  outputs (e.g. "234 → 251 papers selected"). Re-run downstream steps and note the version bump.
- **Iterating**: work in small slices. Get 10 items working end to end on disk, verify by reading them,
  then scale. Each iteration ends with its verification evidence in the progress file.
- **Contradicting a paper-backed rule with data** (e.g. PCMCI+ finds no link the literature asserts) is a
  *finding*, not an error. Record both. Don't delete either.
- Log user-visible changes in `docs/CHANGELOG.md` (date, what, why, decision id).

## 7. Evidence weighting principles (detail in `causal/CONTRACT.md`)

- Literature edge weight grows with the number of **independent** supporting papers, journal quality, study
  design strength, consistency of direction and region match. It shrinks with contradicting papers.
- Data edge weight comes from effect size, significance and stability (bootstrap, year-by-year).
- News evidence weight comes from source reliability × **independent** corroboration (syndicated copies of one
  story count once) × recency.
- Weights are stored *with their components*, so any weight can be explained and recomputed.

## 8. Phases (see `docs/ROADMAP.md`)

1. **Corpus**: discover → score → acquire papers (Springer + Elsevier top journals first, then other top venues).
2. **Extraction + ontology**: claims with quotes; map to external ontologies.
3. **KG + literature causal chains**, weighted.
4. **Data layer**: ground-truth PM2.5, weather, satellite, fires, calendars; data-discovered chains (PCMCI+).
5. **News pipeline**: ingestion → relevance → events → corroboration weights → KG.
6. **Forecast** (3–5 / 7–10 / 10–15 d) and **benchmarks** (ablation by source group).
7. Viewer/API (reuse dkgview / CHIP_pitch patterns).
