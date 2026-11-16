"""Known-bad records must fire (CENTRAL.md section 4)."""
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "corpus"))
sys.path.insert(0, str(ROOT / "scripts"))
import importlib.util  # noqa: E402

import corpuslib as cl  # noqa: E402


def _load(name):
    spec = importlib.util.spec_from_file_location("mod_" + name[:2], ROOT / "scripts" / name)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


score = _load("12_score.py")
select = _load("13_select.py")

GOOD_ABS = "We analysed PM2.5 and haze episodes in Lahore using boundary layer height, wind speed and relative humidity observations from 2015-2020."


def cand(**kw):
    base = dict(openalex_id="W1", doi="10.1/a", title="Boundary layer height controls PM2.5 haze in Lahore", abstract=GOOD_ABS,
                year=2021, publication_date="2021-01-01", type="article", is_review=False, is_retracted=False, language="en",
                venue_id="S1", venue_name="Atmospheric Environment", publisher="Elsevier BV", host_org="P1", issn_l="1352-2310",
                phase="1a", cited_by_count=10, fwci=1.0, citation_pct=0.9, oa_status="gold", best_oa_pdf_url=None, oa_urls="[]",
                buckets="[]", bucket_hits="{}", primary_bucket=None, region_tags='["pakistan"]', first_seen_query="B01:x", harvested_at="x")
    base.update(kw)
    return base


VEN = pd.DataFrame([{"venue_id": "S1", "sjr_best_quartile": "Q1", "citedness_pct": 0.9},
                    {"venue_id": "S9", "sjr_best_quartile": "Q4", "citedness_pct": 0.1}])


def run(rows, **kw):
    return select.select(score.score_df(pd.DataFrame(rows), VEN), **kw)


def test_good_record_is_selected():
    df = run([cand()])
    assert bool(df.iloc[0]["selected"]), df.iloc[0]["reason"]
    assert df.iloc[0]["s_relevance"] >= 12


def test_retracted_is_excluded():
    df = run([cand(is_retracted=True)])
    r = df.iloc[0]
    assert not r["selected"] and "retracted" in r["reason"]


def test_non_english_excluded_but_kept():
    df = run([cand(language="zh")])
    assert len(df) == 1 and not df.iloc[0]["selected"] and "non-English" in df.iloc[0]["reason"]


def test_no_outcome_term_gives_zero_stage_a():
    a, b, _ = cl.relevance_stage_a("Boundary layer height and wind speed in the Lahore region",
                                   "We study wind speed, relative humidity and temperature inversion frequency in winter.")
    assert a == 0.0 and b is None
    df = run([cand(title="Wind speed and boundary layer height climatology", abstract="Wind speed, humidity and temperature inversion statistics.")])
    assert df.iloc[0]["s_relevance"] == 0 and not df.iloc[0]["selected"] and "relevance floor" in df.iloc[0]["reason"]


def test_no_driver_term_gives_zero_stage_a():
    a, b, _ = cl.relevance_stage_a("PM2.5 concentrations in hospitals", "PM2.5 levels were reported in wards.")
    assert a == 0.0


def test_duplicate_doi_collapsed():
    recs = [cand(openalex_id="W1", doi="10.1/ABC"), cand(openalex_id="W2", doi="https://doi.org/10.1/abc")]
    out = cl.dedupe(recs)
    assert len(out) == 1 and len(out[0]["dup_ids"]) == 1


def test_preprint_published_pair_keeps_published():
    t = "Boundary layer height controls PM2.5 haze formation in the Indo-Gangetic Plain"
    pre = cand(openalex_id="W9", doi="10.5194/acp-2020-1-discussions", title=t, venue_name="Atmospheric chemistry and physics discussions", cited_by_count=50)
    pub = cand(openalex_id="W3", doi="10.5194/acp-21-1", title=t + ".", venue_name="Atmospheric chemistry and physics", cited_by_count=5, year=2021)
    out = cl.dedupe([pre, pub])
    assert len(out) == 1 and out[0]["openalex_id"] == "W3" and out[0]["dup_ids"] == ["W9"]


def test_different_papers_not_collapsed():
    out = cl.dedupe([cand(openalex_id="W1", doi="10.1/a", title="Aaaa bbbb cccc dddd eeee ffff gggg"),
                     cand(openalex_id="W2", doi="10.1/b", title="Zzzz yyyy xxxx wwww vvvv uuuu tttt")])
    assert len(out) == 2


def test_abstract_rebuild_and_missing():
    assert cl.rebuild_abstract({"Haze": [0], "is": [1], "bad": [2]}) == "Haze is bad"
    assert cl.rebuild_abstract(None) is None


def test_low_venue_not_selected():
    df = run([cand(venue_id="S9")])
    assert not df.iloc[0]["selected"] and "venue floor" in df.iloc[0]["reason"]


def test_extended_tier_for_passing_paper_outside_quota():
    rows = [cand(openalex_id=f"W{i}", doi=f"10.1/{i}", title=f"Boundary layer height controls PM2.5 haze case {i} in Lahore") for i in range(1, 40)]
    df = run(rows, quota={"1a": 3, "1b": 3}, target={"1a": 5, "1b": 5})
    assert df["selected"].all() and set(df["tier"]) == {"core", "extended"}
