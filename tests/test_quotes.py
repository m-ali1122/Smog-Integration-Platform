"""The claim checker must FIRE on known-bad input and pass a good one."""
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("chk", ROOT / "scripts" / "31_check_claims.py")
chk = importlib.util.module_from_spec(spec)
spec.loader.exec_module(chk)

ECO = "http://purl.obolibrary.org/obo/ECO_0000204"
IRIS = {ECO: "eco", "http://x/envo": "envo"}
LABELS = {"PM2.5", "wind speed"}
PAGES = {
    1: "Methods. We used ERA5 data.\nHigher wind speed was associated with lower PM2.5 (r = −0.42, p < 0.01) in Lahore.\n"
       "Concentrations rose by 12 % during long-\nterm burning and by 1–3 days.",
    2: "On page two only: the lag was 2 days.",
}


def paper(**claim_over):
    c = {"claim_id": "W1#c1", "cause": {"label": "wind speed", "kind": "met_variable"},
         "effect": {"label": "PM2.5", "kind": "pollutant"}, "direction": "decreases", "lag": None,
         "magnitude": {"value": -0.42, "unit": None, "ci_low": None, "ci_high": None, "metric": "r"},
         "condition": None, "region": None, "period": None, "study_design": "statistical_model",
         "evidence_eco": ECO, "page": 1,
         "quote": "Higher wind speed was associated with lower PM2.5 (r = −0.42, p < 0.01) in Lahore.",
         "is_own_finding": True, "dataset_ids": ["d1"], "cause_term": "wind speed", "effect_term": "PM2.5"}
    c.update(claim_over)
    d = {"dataset_id": "d1", "name": "ERA5", "provider": None, "variables": [], "kind": "reanalysis",
         "source_group": "weather", "spatial": None, "temporal": None, "url_or_doi": None, "page": 1,
         "quote": "We used ERA5 data."}
    return {"openalex_id": "W1", "doi": None, "extractor": "t", "extracted_at": "x", "datasets": [d], "claims": [c]}


def errs(p):
    r = chk.check_paper(p, PAGES, IRIS, LABELS)
    return r["claims"]["W1#c1"] + r["top"] + r["datasets"]["d1"]


def test_good_passes():
    assert errs(paper()) == []


def test_fabricated_quote_fires():
    assert any("NOT found" in e for e in errs(paper(quote="Wind speed strongly reduces PM2.5 everywhere.")))


def test_wrong_page_fires():
    assert any("NOT found" in e for e in errs(paper(page=2)))


def test_magnitude_not_in_quote_fires():
    m = {"value": -0.57, "unit": None, "ci_low": None, "ci_high": None, "metric": "r"}
    assert any("not in quote" in e for e in errs(paper(magnitude=m)))


def test_lost_minus_in_magnitude_fires():
    m = {"value": 0.42, "unit": None, "ci_low": None, "ci_high": None, "metric": "r"}
    assert any("not in quote" in e for e in errs(paper(magnitude=m)))


def test_lost_minus_in_quote_fires():
    # quote starts at the digits of "-0.42": page has a sign minus before it
    assert any("NOT found" in e for e in errs(paper(quote="0.42, p < 0.01) in Lahore.", magnitude=None)))


def test_negative_magnitude_needs_minus_but_range_is_positive():
    q = "Concentrations rose by 12 % during long-term burning and by 1–3 days."
    ok = {"value": 3, "unit": "days", "ci_low": None, "ci_high": None, "metric": "other"}
    assert errs(paper(quote=q, magnitude=ok)) == []
    bad = {"value": -3, "unit": "days", "ci_low": None, "ci_high": None, "metric": "other"}
    assert any("not in quote" in e for e in errs(paper(quote=q, magnitude=bad)))


def test_hyphenation_and_unicode_tolerated():
    q = "Concentrations rose by 12 % during long-term burning"
    assert errs(paper(quote=q, magnitude=None)) == []


def test_unresolved_dataset_and_bad_eco_fire():
    assert any("does not resolve" in e for e in errs(paper(dataset_ids=["d9"])))
    assert any("not in term_map" in e for e in errs(paper(evidence_eco="http://made/up")))
    assert any("not an ECO" in e for e in errs(paper(evidence_eco="http://x/envo")))


def test_lag_only_if_stated():
    q = "On page two only: the lag was 2 days."
    good = {"value": 2, "unit": "days", "quote_supports": True}
    assert errs(paper(page=2, quote=q, magnitude=None, lag=good)) == []
    bad = {"value": 5, "unit": "days", "quote_supports": True}
    assert any("lag value" in e for e in errs(paper(page=2, quote=q, magnitude=None, lag=bad)))


def test_bad_enum_and_term_fire():
    assert any("direction" in e for e in errs(paper(direction="up")))
    assert any("cause_term" in e for e in errs(paper(cause_term="not a term")))


def test_percent_range_is_positive():
    q = "Concentrations rose by 12 % during long-term burning and by 1\u20133 days."
    from_pct = chk.number_in_quote(17, "reduced by 11%\u221217% provided that")
    assert from_pct
    assert not chk.number_in_quote(-17, "reduced by 11%\u221217% provided that")
    assert chk.number_in_quote(-0.4, "r = \u22120.4 here") and not chk.number_in_quote(0.4, "r = \u22120.4 here")


def test_hyphenation_decided_per_occurrence():
    # one real hyphen kept at a line break, another word re-joined, in the same quote
    page = "a long-\nterm effect of depo-\nsition on air"
    assert chk.find_quote("a long-term effect of deposition on air", page)
    assert chk.find_quote("a longterm effect of deposition on air", page)  # hyphen dropped at line break
    assert not chk.find_quote("a long-term effect of absorption on air", page)


def test_spaced_minus_counts_as_negative_but_not_ranges():
    for q in ("r = – 0.16 here", "r = - 0.16 here", "(− 0.16)", "a value of – 0.16", "p > – 0.16"):
        assert chk.number_in_quote(-0.16, q), q
        assert not chk.number_in_quote(0.16, q), q
    # lost minus still fires; range "11%-17%" is not negative
    assert not chk.number_in_quote(-0.16, "r = 0.16 here")
    assert not chk.number_in_quote(-17, "reduced by 11% – 17% overall")
    assert chk.number_in_quote(17, "reduced by 11% – 17% overall")
    assert not chk.number_in_quote(-3, "from 1 – 3 days")


def test_associated_direction_allowed():
    assert errs(paper(direction="associated")) == []


MARGIN_PAGES = {1: "Fires were originating \n286 \nover the crop-residue belt, raising PM2.5 by 45 % in\n1\t\n \xa0\nthe season."}


def _merrs(quote, magnitude=None, **kw):
    p = paper(page=1, quote=quote, magnitude=magnitude, **kw)
    r = chk.check_paper(p, MARGIN_PAGES, IRIS, LABELS)
    return r["claims"]["W1#c1"]


def test_margin_clean_quote_passes():
    assert _merrs("Fires were originating over the crop-residue belt, raising PM2.5 by 45 % in the season.") == []


def test_margin_quote_with_numbers_passes():
    assert _merrs("Fires were originating \n286 \nover the crop-residue belt, raising PM2.5 by 45 % in\n1\t\n \xa0\nthe season.") == []


def test_number_inside_sentence_still_fires():
    assert any("NOT found" in e for e in _merrs("Fires were originating over the crop-residue belt, raising PM2.5 by 46 % in the season."))


def test_magnitude_only_as_margin_number_fires():
    m = {"value": 286, "unit": None, "ci_low": None, "ci_high": None, "metric": "other"}
    q = "Fires were originating \n286 \nover the crop-residue belt, raising PM2.5 by 45 % in the season."
    assert any("not in quote" in e for e in _merrs(q, m))
    ok = {"value": 45, "unit": "%", "ci_low": None, "ci_high": None, "metric": "percent"}
    assert _merrs(q, ok) == []


def test_levels_must_be_in_quote():
    q = "Concentrations rose by 12 % during long-term burning and by 1\u20133 days."
    lv = {"before": 12, "after": 3, "unit": "x"}
    assert errs(paper(quote=q, magnitude=None, levels=lv)) == []
    lv = {"before": 12, "after": 99, "unit": "x"}
    assert any("levels.after" in e for e in errs(paper(quote=q, magnitude=None, levels=lv)))
