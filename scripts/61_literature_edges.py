#!/usr/bin/env python3
"""Aggregate claims into literature edges (causal/CONTRACT.md section A; weighting: docs/decisions/0005-edge-weighting.md).

Reads kg/out/{claims,papers,concepts}.parquet + corpus/scoring/scored.csv (s_venue, s_impact). Writes
causal/literature_edges.parquet, kg/out/edges.parquet, updates claims.parquet edge_id and adds edge nodes
(prov:wasDerivedFrom claims) to kg/out/store (named graph .../rules/literature) and kg/out/smog-kg.nq.
Idempotent: the edge graph is cleared and rebuilt on every run.
"""
from __future__ import annotations
import argparse, json, math, sys, collections
from pathlib import Path
import numpy as np
import pandas as pd
import pyoxigraph as ox

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from lib.paths import KG, CAUSAL, CORPUS  # noqa: E402
from kg import kglib as K  # noqa: E402

OUT = KG / "out"
VENUE_MIN = 16.0            # causal/CONTRACT.md: s_venue >= 16 (SJR Q1=25, Q2=16 on the 0-25 scale of corpus/scoring/RUBRIC.md)
N_RULE, CONSIST_RULE = 4, 0.75
SIGNED = ("increases", "decreases")
STATING = ("increases", "decreases", "no_effect")   # a paper "states a direction"; mixed/nonlinear/associated are neutral (not contradiction)
# design strength per paper (design choice, decision 0005): best design among its claims for the pair
DESIGN_W = {"causal_method": 1.0, "statistical_model": 0.8, "ctm_model": 0.8, "field_campaign": 0.8,
            "satellite": 0.6, "observational_timeseries": 0.6, "other": 0.4, "review": 0.0}
N_CAP = 8.0                 # evidence saturates at 8 full-quality independent papers (ln(1+8))
REGION_FLOOR = 0.75         # region_match modifies the weight in [0.75, 1]


def paper_direction(dirs: list[str]) -> str:
    c = collections.Counter(dirs).most_common()
    if len(c) > 1 and c[0][1] == c[1][1]:
        return "mixed"
    return c[0][0]


def build_edges(claims: pd.DataFrame, papers: pd.DataFrame, scored: pd.DataFrame):
    pinfo = papers.set_index("paper_id")
    sc = scored.set_index("openalex_id")
    rows, claim_edge = [], {}
    pairs = claims[claims.cause_concept_id != claims.effect_concept_id].groupby(["cause_concept_id", "effect_concept_id"])
    for (cc, ec), g in pairs:
        eid = K.edge_id(cc, ec)
        for cid in g.claim_id:
            claim_edge[cid] = eid
        # reviews/citing claims count 0 as independent support
        g = g.assign(counts=g.is_own_finding & (g.study_design != "review") & ~g.paper_id.map(pinfo.is_review))
        own = g[g.counts]
        pdir = {pid: paper_direction(list(x.direction)) for pid, x in own.groupby("paper_id")}
        signed_votes = collections.Counter(d for d in pdir.values() if d in SIGNED)
        if signed_votes:
            direction = max(signed_votes.items(), key=lambda kv: (kv[1], kv[0] == "increases"))[0]
        elif pdir:
            direction = collections.Counter(pdir.values()).most_common(1)[0][0]
        else:
            direction = collections.Counter(g.direction).most_common(1)[0][0]
        stating = [p for p, d in pdir.items() if d in STATING]
        if direction == "associated":
            agree = list(pdir)                       # nobody stated a sign: every own paper supports the relation
        else:
            agree = [p for p, d in pdir.items() if d == direction]
        contra = [p for p in stating if p not in agree]
        consistency = len(agree) / len(stating) if direction != "associated" and stating else 1.0
        qual = [p for p in agree if sc.s_venue.get(p, 0) >= VENUE_MIN]
        sup_claims = own[own.paper_id.isin(agree)]
        design_best = {p: max(DESIGN_W.get(d, 0.4) for d in x.study_design) for p, x in sup_claims.groupby("paper_id")}
        q = {p: sc.s_venue.get(p, 0) / 25.0 * (0.5 + 0.5 * design_best.get(p, 0.4)) for p in agree}
        mean_venue = float(np.mean([sc.s_venue.get(p, np.nan) for p in agree])) if agree else 0.0
        mean_impact = float(np.mean([sc.s_impact.get(p, np.nan) for p in agree])) if agree else 0.0
        design_mix = dict(collections.Counter(sup_claims.study_design)) if len(sup_claims) else {}
        region_match = float(sup_claims.country_iso3.isin(K.SOUTH_ASIA).mean()) if len(sup_claims) else 0.0
        years = papers[papers.paper_id.isin(g.paper_id)].year
        rows.append(dict(
            edge_id=eid, cause_concept_id=cc, effect_concept_id=ec, direction=direction,
            ro_predicate=K.PREDICATE.get(direction), n_claims=len(g), n_support=len(agree), n_contra=len(contra),
            n_papers=g.paper_id.nunique(), mean_venue=mean_venue, mean_impact=mean_impact,
            design_mix_json=json.dumps(design_mix, sort_keys=True), region_match=region_match, consistency=consistency,
            n_support_qualified=len(qual), n_nonindependent_claims=int((~g.counts).sum()),
            sum_quality=float(sum(q.values())), design_best_mean=float(np.mean(list(design_best.values()))) if design_best else 0.0,
            countries=sorted(set(g.country_iso3.dropna())),
            source_groups=sorted({s for x in g.source_groups for s in x}),
            year_min=int(years.min()), year_max=int(years.max()), claim_ids=sorted(g.claim_id)))
    e = pd.DataFrame(rows)
    # ---- three candidate formulas (docs/decisions/0005); all stored, `weight` = chosen one (A)
    ev = np.log1p(e.sum_quality) / math.log1p(N_CAP)
    e["weight_a_logcount"] = (ev.clip(upper=1) * e.consistency * (REGION_FLOOR + (1 - REGION_FLOOR) * e.region_match)).round(6)
    e["grade_level"] = e.apply(grade_level, axis=1)
    e["weight_b_grade"] = e.grade_level.map({1: 0.25, 2: 0.5, 3: 0.75, 4: 1.0}) * (e.n_support > 0)
    sat = (e.n_support / N_CAP).clip(upper=1)
    e["weight_c_wsum"] = (0.35 * sat + 0.2 * e.mean_venue / 25 + 0.1 * e.mean_impact / 20 + 0.1 * e.design_best_mean
                          + 0.1 * e.region_match + 0.15 * e.consistency - 0.2 * (e.n_contra / (e.n_support + e.n_contra).clip(lower=1))
                          ).clip(0, 1) * (e.n_support > 0)
    e["weight"] = e.weight_a_logcount
    rule = (e.n_support_qualified >= N_RULE) & (e.consistency >= CONSIST_RULE) & e.direction.isin(SIGNED)
    e["tier"] = np.where(rule, "rule", "candidate")
    return e.sort_values(["weight", "n_support", "edge_id"], ascending=[False, False, True]).reset_index(drop=True), claim_edge


def grade_level(r) -> int:
    """GRADE-like level 1 (very low) .. 4 (high). Start: 2 (observational); 3 if the support includes a causal-inference
    or process-model design; +1 for >=4 qualified papers with consistency>=0.9; -1 inconsistency (<0.75); -1 imprecision (<2 papers)."""
    mix = json.loads(r.design_mix_json)
    lvl = 3 if any(k in mix for k in ("causal_method", "ctm_model")) else 2
    if r.n_support_qualified >= 4 and r.consistency >= 0.9:
        lvl += 1
    if r.consistency < 0.75:
        lvl -= 1
    if r.n_support < 2:
        lvl -= 1
    return int(min(4, max(1, lvl)))


def write_store(e: pd.DataFrame):
    st = ox.Store(str(OUT / "store"))
    g = ox.NamedNode(K.GRAPH + "rules/literature")
    st.remove_graph(g)
    N, P = ox.NamedNode, K.SMOG
    lit = lambda v, dt=None: ox.Literal(str(v), datatype=ox.NamedNode(dt)) if dt else ox.Literal(str(v))
    qs = []
    qs.append(ox.Quad(N(K.ID + "activity/61_literature_edges"), N(K.RDF + "type"), N(K.PROV + "Activity"), g))
    for r in e.itertuples():
        s = N(K.edge_iri(r.edge_id))
        add = lambda p, o: qs.append(ox.Quad(s, N(p), o, g))
        add(K.RDF + "type", N(P + "LiteratureEdge"))
        add(P + "cause", N(K.concept_iri(r.cause_concept_id))); add(P + "effect", N(K.concept_iri(r.effect_concept_id)))
        add(P + "direction", lit(r.direction)); add(P + "tier", lit(r.tier))
        if isinstance(r.ro_predicate, str):
            add(P + "roPredicate", N(r.ro_predicate))
        for k in ("n_claims", "n_support", "n_contra", "n_papers", "n_support_qualified", "year_min", "year_max"):
            add(P + k, lit(int(getattr(r, k)), K.XSD + "integer"))
        for k in ("mean_venue", "mean_impact", "region_match", "consistency", "weight", "weight_a_logcount",
                  "weight_b_grade", "weight_c_wsum"):
            add(P + k, lit(float(getattr(r, k)), K.XSD + "double"))
        add(P + "designMix", lit(r.design_mix_json)); add(P + "weightFormula", lit("A_logcount (decision 0005)"))
        for cid in r.claim_ids:
            add(K.PROV + "wasDerivedFrom", N(K.claim_iri(cid)))
        add(K.PROV + "wasGeneratedBy", N(K.ID + "activity/61_literature_edges"))
    st.bulk_extend(qs)
    st.flush()
    st.dump(str(OUT / "smog-kg.nq"), format=ox.RdfFormat.N_QUADS)
    return len(qs)


def main():
    argparse.ArgumentParser(description=__doc__).parse_args()
    claims = pd.read_parquet(OUT / "claims.parquet")
    papers = pd.read_parquet(OUT / "papers.parquet")
    scored = pd.read_csv(CORPUS / "scoring/scored.csv")
    e, claim_edge = build_edges(claims, papers, scored)
    claims["edge_id"] = claims.claim_id.map(claim_edge)
    claims.to_parquet(OUT / "claims.parquet", index=False)
    CAUSAL.mkdir(exist_ok=True)
    e.to_parquet(CAUSAL / "literature_edges.parquet", index=False)
    contract_cols = ["edge_id", "cause_concept_id", "effect_concept_id", "direction", "ro_predicate", "n_claims", "n_support",
                     "n_contra", "n_papers", "mean_venue", "mean_impact", "design_mix_json", "region_match", "consistency",
                     "weight", "tier", "countries", "source_groups", "year_min", "year_max"]
    extra = [c for c in e.columns if c not in contract_cols]
    e[contract_cols + extra].to_parquet(OUT / "edges.parquet", index=False)
    n = write_store(e)
    print(f"edges {len(e)} (rule {int((e.tier == 'rule').sum())}); claims with edge {claims.edge_id.notna().sum()}/{len(claims)}; edge quads {n}")


if __name__ == "__main__":
    main()
