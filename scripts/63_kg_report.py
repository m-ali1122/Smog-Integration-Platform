#!/usr/bin/env python3
"""Write kg/out/stats.json and kg/out/KG-REPORT.md from the built tables."""
from __future__ import annotations
import argparse, json, sys
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from lib.paths import KG  # noqa: E402
OUT = KG / "out"


def main():
    argparse.ArgumentParser(description=__doc__).parse_args()
    P, C, K_, E, D = (pd.read_parquet(OUT / f"{n}.parquet") for n in ("papers", "claims", "concepts", "edges", "datasets"))
    pages = set(zip(C.paper_id, C.page)) | set(zip(D.paper_id, D.page))
    stats = dict(papers=len(P), claims=len(C), concepts=len(K_), edges=len(E), rule_edges=int((E.tier == "rule").sum()),
                 datasets=len(D), countries=int(C.country_iso3.dropna().nunique()), year_min=int(P.year.min()),
                 year_max=int(P.year.max()), pdf_pages_cited=len(pages))
    (OUT / "stats.json").write_text(json.dumps(stats, indent=1) + "\n")
    lab = K_.set_index("concept_id").label
    top = E[E.tier == "rule"].nlargest(25, "weight")
    unm = K_[~K_.mapped]
    ctab = lambda d: "\n".join(f"| {k} | {v} |" for k, v in d.items())
    md = f"""# Smog-KG literature graph: build report

Built by `scripts/60_build_kg.py` -> `61_literature_edges.py` -> `62_verify_kg.py` -> `63_kg_report.py`. Engine: pyoxigraph.

## Counts
| | n |
|---|---|
{ctab(stats)}
| claims with an edge | {int(C.edge_id.notna().sum())} (9 self-loop claims, cause = effect concept, get none) |
| claims is_own_finding | {int(C.is_own_finding.sum())} |
| mapped concepts (ontology term) / unmapped | {int(K_.mapped.sum())} / {len(unm)} |
| claim sides on unmapped concepts | {int(C.cause_concept_id.str.startswith('raw-').sum() + C.effect_concept_id.str.startswith('raw-').sum())} of {2 * len(C)} |

Edge tiers: {E.tier.value_counts().to_dict()}. Edge directions: {E.direction.value_counts().to_dict()}.
Weights: formula A (docs/decisions/0005-edge-weighting.md); GRADE-like and weighted-sum variants are stored in edges.parquet.

## Concept categories (majority vote of claim `kind`, see kg/CONTRACT.md)
| category | concepts |
|---|---|
{ctab(K_.category.value_counts().to_dict())}

## Top 25 rule edges by weight
| # | cause | direction | effect | n_support | qualified (s_venue>=16) | contra | consistency | region_match | weight |
|---|---|---|---|---|---|---|---|---|---|
""" + "\n".join(f"| {i+1} | {lab[r.cause_concept_id]} | {r.direction} | {lab[r.effect_concept_id]} | {r.n_support} | {r.n_support_qualified} | {r.n_contra} | {r.consistency:.2f} | {r.region_match:.2f} | {r.weight:.3f} |"
                  for i, r in enumerate(top.itertuples())) + f"""

Only {len(top)} edges pass the rule threshold (>= 4 independent qualified papers and >= 75% direction agreement).

## Known gaps
- 460 of 548 concepts are unmapped raw labels (`raw-...`, no ontology IRI, almost all singletons). 479 of 2,720 claim sides use them. They form candidate edges only in practice. Mapping them is ontology/extraction work, not done here.
- Concept fragmentation: `PM2.5` (ENVO term, 449 claims) and `PM2.5 mass concentration` (CF name, 8 claims) have different external IRIs, so they are not merged (merge only on identical IRI; none existed).
- Wind speed -> PM2.5 (decreases) and boundary layer height -> PM2.5 (decreases) are candidates, not rules: direction agreement 71% (5 vs 2 papers) and 55% (6 vs 5 papers) (the literature has conflicting signs; see decision 0005).
- Concepts have no `chemistry` or `health_outcome` members: those categories cannot be derived from claim `kind` (kind has no such values).
- Author-overlap de-duplication of "independent" papers not applied (no author data in corpus/candidates.parquet).
- 9 claims with identical cause and effect concept are kept as claims but belong to no edge.
- `ontology/cache/ns_prov.ttl` contains a relative IRI (`<#>`); it was loaded leniently into the TBox graph.
- Weights are not calibrated probabilities.
"""
    (OUT / "KG-REPORT.md").write_text(md)
    print(json.dumps(stats))


if __name__ == "__main__":
    main()
