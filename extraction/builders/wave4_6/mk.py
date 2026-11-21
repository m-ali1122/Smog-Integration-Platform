import sys, json, datetime, importlib.util
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
spec = importlib.util.spec_from_file_location("chk", ROOT / "scripts" / "31_check_claims.py")
chk = importlib.util.module_from_spec(spec); spec.loader.exec_module(chk)
IRI, LABELS = chk.load_term_map()
ECO = {"stat": "http://purl.obolibrary.org/obo/ECO_0000361", "model": "http://purl.obolibrary.org/obo/ECO_0007672",
       "obs": "http://purl.obolibrary.org/obo/ECO_0000000", "auth": "http://purl.obolibrary.org/obo/ECO_0000204",
       "inf": "http://purl.obolibrary.org/obo/ECO_0006185", "rev": "http://purl.obolibrary.org/obo/ECO_0006151"}
class Paper:
    def __init__(s, oid, doi):
        s.oid, s.doi, s.pages = oid, doi, chk.load_pages(oid); s.datasets=[]; s.claims=[]
    def fixq(s, q):
        # manuscript line-number margins are ignored by the checker (whole-integer lines stripped from page and quote),
        # so quotes are written clean and used as-is
        return q
    def _page(s, q, page=None):
        cands = [page] if page else sorted(s.pages)
        for p in cands:
            if chk.find_quote(q, s.pages[p]): return p
        raise SystemExit(f"QUOTE NOT FOUND: {q[:90]!r}")
    def ds(s, name, kind, group, quote, provider=None, variables=(), spatial=None, temporal=None, url=None, page=None):
        s.datasets.append(dict(dataset_id=f"d{len(s.datasets)+1}", name=name, provider=provider, variables=list(variables),
            kind=kind, source_group=group, spatial=spatial, temporal=temporal, url_or_doi=url, page=s._page(s.fixq(quote),page), quote=s.fixq(quote)))
        return s.datasets[-1]["dataset_id"]
    def c(s, *a, **k):
        return s._c(*a, **{**s.D, **k}) if hasattr(s,'D') else s._c(*a, **k)
    def _c(s, cause, ck, effect, ek, direction, quote, own=True, ct=None, et=None, mag=None, levels=None, lag=None, cond=None,
          region=None, period=None, design="observational_timeseries", eco="stat", ds=(), page=None):
        m = None
        if mag:
            v, u, metric = mag[:3]; lo, hi = (mag[3:5] + (None, None))[:2] if len(mag) > 3 else (None, None)
            m = dict(value=v, unit=u, ci_low=lo, ci_high=hi, metric=metric)
        lg = dict(value=lag[0], unit=lag[1], quote_supports=True) if lag else None
        rg = dict(label=region[0], country_iso3=region[1], lat=region[2] if len(region)>2 else None, lon=region[3] if len(region)>3 else None) if region else None
        pr = dict(zip(("from","to"), period)) if period else None
        s.claims.append(dict(claim_id=f"{s.oid}#c{len(s.claims)+1}", cause=dict(label=cause, kind=ck), effect=dict(label=effect, kind=ek),
            direction=direction, lag=lg, magnitude=m, condition=cond, region=rg, period=pr, study_design=design,
            evidence_eco=ECO.get(eco, eco), page=s._page(s.fixq(quote),page), quote=s.fixq(quote), is_own_finding=own, dataset_ids=list(ds),
            cause_term=ct, effect_term=et))
        if levels: s.claims[-1]["levels"] = dict(before=levels[0], after=levels[1], unit=levels[2])  # schema v2.2
    def save(s):
        d = dict(openalex_id=s.oid, doi=s.doi, extractor="claude-sonnet-5-5 (in-context, smog-kg wave4_6)",
                 extracted_at=datetime.date.today().isoformat(), datasets=s.datasets, claims=s.claims)
        out = ROOT/"extraction"/"papers"/f"{s.oid}.json"
        out.write_text(json.dumps(d, indent=1, ensure_ascii=False), encoding="utf-8")
        r = chk.check_paper(d, s.pages, IRI, LABELS)
        bad = {k:v for k,v in {**r["claims"], **r["datasets"]}.items() if v}
        print(f"{s.oid}: {len(s.claims)} claims, {len(s.datasets)} datasets, failures={bad or 0}")
