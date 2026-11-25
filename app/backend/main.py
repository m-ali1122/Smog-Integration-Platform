"""Smog-KG API (port 8810). Contract: app/CONTRACT.md. All tables are loaded into memory at startup."""
from __future__ import annotations

import heapq
import json
import os
import re
import threading
from collections import OrderedDict, defaultdict
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FutTimeout
from functools import lru_cache
from itertools import islice
from pathlib import Path
from typing import Any, Callable

import numpy as np
import orjson
import pandas as pd
import pyarrow.parquet as pq
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles

ROOT = Path(os.environ.get("SMOGKG_ROOT", Path(__file__).resolve().parents[2]))
KG_OUT = Path(os.environ.get("SMOGKG_KG_OUT", ROOT / "kg" / "out"))
if not KG_OUT.is_absolute():
    KG_OUT = ROOT / KG_OUT
DIST = ROOT / "app" / "frontend" / "dist"
CACHE_DIR = Path(__file__).resolve().parent / "cache"
SCHEMA_VERSION = "1"
PDF_ROOT = (ROOT / "corpus" / "pdfs").resolve()


class JSON(Response):
    media_type = "application/json"

    def render(self, content: Any) -> bytes:
        return orjson.dumps(content, option=orjson.OPT_SERIALIZE_NUMPY | orjson.OPT_NON_STR_KEYS)


# ----------------------------------------------------------------------------- data
class Data:
    def __init__(self) -> None:
        r = lambda n: pd.read_parquet(KG_OUT / n)
        self.papers = r("papers.parquet")
        self.claims = r("claims.parquet")
        self.concepts = r("concepts.parquet")
        self.edges = r("edges.parquet")
        self.datasets = r("datasets.parquet")
        self.papers_by_id = self.papers.set_index("paper_id", drop=False)
        self.cat = dict(zip(self.concepts.concept_id, self.concepts.category))
        self.concept_rec = {c["concept_id"]: c for c in self.concepts.to_dict("records")}
        self.edge_rec = {e["edge_id"]: e for e in self.edges.to_dict("records")}
        c = self.claims
        c["_cause_cat"] = c.cause_concept_id.map(self.cat)
        c["_effect_cat"] = c.effect_concept_id.map(self.cat)
        em = self.edges.set_index("edge_id")
        c["_tier"] = c.edge_id.map(em["tier"])
        c["_nsup"] = c.edge_id.map(em["n_support"])
        c["_text"] = (c.cause_label.fillna("") + " | " + c.effect_label.fillna("") + " | "
                      + c.quote.fillna("")).str.lower()
        self.paper_meta = self.papers_by_id[["title", "venue_name", "doi", "pdf_relpath"]]
        self.pdf_ok = set(self.papers.paper_id[self.papers.pdf_relpath.notna()])
        # standalone data tables
        D = ROOT / "data"
        self.places = pd.read_csv(D / "places.csv")
        self.gt = pd.read_parquet(D / "derived/ground_truth_daily.parquet")
        self.gt = self.gt[self.gt.meets_75pct.fillna(False).astype(bool)]
        self.aq = pd.read_parquet(D / "derived/aq_model_daily.parquet")
        self.wx = pd.read_parquet(D / "derived/weather_daily.parquet")
        fire = pd.read_parquet(D / "derived/fire_daily.parquet")
        self.fire = fire[fire.radius_km == 100]
        self.standards = pd.read_csv(D / "derived/aq_classes.csv")
        self.series_cache: dict[str, pd.DataFrame] = {}
        self.news_lock = threading.Lock()
        self.news: pd.DataFrame | None = None
        news_pq = ROOT / "news" / "articles.parquet"
        self.news_articles = pq.ParquetFile(news_pq).metadata.num_rows if news_pq.exists() else 0
        self.sparql_store = open_store()


def open_store():
    import pyoxigraph as ox
    store_dir = KG_OUT / "store"
    nq = KG_OUT / "smog-kg.nq"
    if store_dir.is_dir() and any(store_dir.iterdir()):
        try:
            return ox.Store.read_only(str(store_dir))
        except Exception as e:  # noqa: BLE001 - logged, fall back to nq
            print(f"[smogkg] read_only store failed ({e}); trying nq")
    if nq.exists():
        s = ox.Store()
        s.bulk_load(path=str(nq), format=ox.RdfFormat.N_QUADS)
        return s
    print("[smogkg] no RDF store found; /api/sparql disabled")
    return None


DATA: Data | None = None


def D() -> Data:
    global DATA
    if DATA is None:
        DATA = Data()
    return DATA


# ----------------------------------------------------------------------------- helpers
def py(v: Any) -> Any:
    if isinstance(v, np.ndarray):
        return [py(x) for x in v.tolist()]
    if isinstance(v, (np.integer,)):
        return int(v)
    if isinstance(v, (np.floating,)):
        return None if np.isnan(v) else float(v)
    if isinstance(v, float) and v != v:
        return None
    if isinstance(v, (pd.Timestamp,)):
        return v.strftime("%Y-%m-%d")
    if v is pd.NA or v is pd.NaT:
        return None
    return v


def records(df: pd.DataFrame, drop: tuple[str, ...] = ()) -> list[dict]:
    cols = [c for c in df.columns if c not in drop and not c.startswith("_")]
    out = []
    for row in df[cols].itertuples(index=False, name=None):
        out.append({c: py(v) for c, v in zip(cols, row)})
    return out


def lst(v: Any) -> list:
    if v is None or (isinstance(v, float) and v != v):
        return []
    return list(v.tolist() if isinstance(v, np.ndarray) else v)


def parse_json(s: Any) -> Any:
    if isinstance(s, str) and s:
        try:
            return json.loads(s)
        except ValueError:
            return s
    return None


FILTER_KEYS = ["source_group", "study_design", "direction", "country", "category", "tier",
               "year_from", "year_to", "min_papers", "q", "own_only"]


def parse_filters(qp) -> dict:
    f: dict = {}
    for k in ("source_group", "study_design", "direction", "country", "category", "tier"):
        v = qp.get(k)
        if v:
            f[k] = [x.strip() for x in v.split(",") if x.strip()]
    for k in ("year_from", "year_to", "min_papers"):
        v = qp.get(k)
        if v not in (None, ""):
            try:
                f[k] = int(v)
            except ValueError:
                raise HTTPException(422, f"{k} must be an integer")
    if qp.get("q"):
        f["q"] = qp["q"].strip().lower()
    if str(qp.get("own_only", "")).lower() in ("1", "true", "yes", "on"):
        f["own_only"] = True
    return f


def apply_filters(c: pd.DataFrame, f: dict, skip: str | None = None) -> pd.DataFrame:
    m = pd.Series(True, index=c.index)
    for k, v in f.items():
        if k == skip:
            continue
        if k == "source_group":
            s = set(v)
            m &= c.source_groups.map(lambda x: bool(s.intersection(lst(x))))
        elif k == "study_design":
            m &= c.study_design.isin(v)
        elif k == "direction":
            m &= c.direction.isin(v)
        elif k == "country":
            m &= c.country_iso3.isin(v)
        elif k == "category":
            m &= c._cause_cat.isin(v) | c._effect_cat.isin(v)
        elif k == "tier":
            m &= c._tier.isin(v)
        elif k == "year_from":
            m &= c.year >= v
        elif k == "year_to":
            m &= c.year <= v
        elif k == "min_papers":
            m &= c._nsup >= v
        elif k == "q":
            m &= c._text.str.contains(re.escape(v), regex=True)
        elif k == "own_only":
            m &= c.is_own_finding.fillna(False).astype(bool)
    return c[m]


def pdf_url(pid: str) -> str | None:
    return f"/api/pdf/{pid}" if pid in D().pdf_ok else None


def enrich_claims(df: pd.DataFrame, with_doi: bool = False) -> list[dict]:
    d = D()
    items = records(df)
    for it in items:
        pm = d.paper_meta.loc[it["paper_id"]] if it["paper_id"] in d.paper_meta.index else None
        it["paper_title"] = py(pm["title"]) if pm is not None else None
        it["venue_name"] = py(pm["venue_name"]) if pm is not None else None
        if with_doi:
            it["doi"] = py(pm["doi"]) if pm is not None else None
            it["year"] = it.get("year")
        it["pdf_url"] = pdf_url(it["paper_id"])
    return items


_memo: "OrderedDict[str, bytes]" = OrderedDict()
_memo_lock = threading.Lock()
MEMO_MAX = 600


def memo(request: Request, build: Callable[[], Any]) -> Response:
    key = request.url.path + "?" + "&".join(sorted(f"{k}={v}" for k, v in request.query_params.multi_items()))
    with _memo_lock:
        hit = _memo.get(key)
        if hit is not None:
            _memo.move_to_end(key)
    if hit is None:
        hit = orjson.dumps(build(), option=orjson.OPT_SERIALIZE_NUMPY | orjson.OPT_NON_STR_KEYS)
        with _memo_lock:
            _memo[key] = hit
            while len(_memo) > MEMO_MAX:
                _memo.popitem(last=False)
    return Response(hit, media_type="application/json")


# ----------------------------------------------------------------------------- app
app = FastAPI(title="Smog-KG API", version=SCHEMA_VERSION)
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
                   allow_methods=["*"], allow_headers=["*"])


@app.on_event("startup")
def _startup() -> None:
    D()


@app.get("/api/health")
def health():
    return {"ok": True, "schema_version": SCHEMA_VERSION}


@app.get("/api/stats")
def stats(request: Request):
    def build():
        d = D()
        c = d.claims
        years = pd.concat([d.papers.year, c.year]).dropna()
        return {
            "papers": len(d.papers), "claims": len(c), "concepts": len(d.concepts), "edges": len(d.edges),
            "rule_edges": int((d.edges.tier == "rule").sum()), "datasets": len(d.datasets),
            "places": len(d.places), "news_articles": int(d.news_articles),
            "pdf_pages_cited": int(c[["paper_id", "page"]].dropna().drop_duplicates().shape[0]),
            "countries": int(c.country_iso3.dropna().nunique()),
            "year_min": int(years.min()) if len(years) else None,
            "year_max": int(years.max()) if len(years) else None,
        }
    return memo(request, build)


def _label(v: str) -> str:
    return str(v).replace("_", " ")


@app.get("/api/facets")
def facets(request: Request):
    def build():
        d = D()
        f = parse_filters(request.query_params)
        out: dict = {}

        def counts(series: pd.Series) -> list[dict]:
            vc = series.dropna().value_counts()
            return [{"value": k, "label": _label(k), "count": int(n)} for k, n in vc.items()]

        out["source_group"] = counts(apply_filters(d.claims, f, "source_group").source_groups
                                     .explode().dropna().astype(str))
        out["study_design"] = counts(apply_filters(d.claims, f, "study_design").study_design)
        out["direction"] = counts(apply_filters(d.claims, f, "direction").direction)
        out["country"] = counts(apply_filters(d.claims, f, "country").country_iso3)
        cc = apply_filters(d.claims, f, "category")
        out["category"] = counts(pd.concat([cc._cause_cat, cc._effect_cat[cc._effect_cat != cc._cause_cat]]))
        out["tier"] = counts(apply_filters(d.claims, f, "tier")._tier)
        years = apply_filters(d.claims, {k: v for k, v in f.items() if k not in ("year_from", "year_to")}).year.dropna()
        out["year"] = {"min": int(years.min()) if len(years) else None, "max": int(years.max()) if len(years) else None}
        return out
    return memo(request, build)


@app.get("/api/graph")
def graph(request: Request, focus: str | None = None, depth: int = 1, limit: int = 300):
    def build():
        d = D()
        f = parse_filters(request.query_params)
        c = apply_filters(d.claims, f)
        c = c[c.edge_id.notna()]
        g = c.groupby("edge_id").size().rename("n_claims_filtered")
        eids = g.index.tolist()
        rows = []
        for eid, n in g.items():
            e = d.edge_rec.get(eid)
            if e is None:
                continue
            rows.append({"id": eid, "source": e["cause_concept_id"], "target": e["effect_concept_id"],
                         "direction": py(e["direction"]), "weight": py(e["weight"]), "tier": py(e["tier"]),
                         "n_support": py(e["n_support"]), "n_claims_filtered": int(n)})
        if focus:
            dep = 2 if depth >= 2 else 1
            adj = defaultdict(list)
            for r in rows:
                adj[r["source"]].append(r)
                adj[r["target"]].append(r)
            seen_nodes, keep, frontier = {focus}, {}, {focus}
            for _ in range(dep):
                nxt = set()
                for n in frontier:
                    for r in adj.get(n, []):
                        keep[r["id"]] = r
                        for x in (r["source"], r["target"]):
                            if x not in seen_nodes:
                                seen_nodes.add(x)
                                nxt.add(x)
                frontier = nxt
            rows = list(keep.values())
        rows.sort(key=lambda r: (-r["n_claims_filtered"], -(r["weight"] or 0), r["id"]))
        total = len(rows)
        rows = rows[: max(1, min(limit, 5000))]
        ids = {x for r in rows for x in (r["source"], r["target"])}
        nodes = []
        for i in sorted(ids):
            cr = d.concept_rec.get(i)
            nodes.append({"id": i, "label": py(cr["label"]) if cr else i, "category": py(cr["category"]) if cr else None,
                          "iri": py(cr["external_iri"]) if cr else None,
                          "n_claims": py(cr["n_claims"]) if cr else None, "n_papers": py(cr["n_papers"]) if cr else None})
        return {"nodes": nodes, "edges": rows, "total_edges": total}
    return memo(request, build)


def concept_out(cid: str) -> dict | None:
    cr = D().concept_rec.get(cid)
    return {k: py(v) for k, v in cr.items()} if cr else None


@app.get("/api/edge/{edge_id}")
def edge(edge_id: str, request: Request):
    def build():
        d = D()
        e = d.edge_rec.get(edge_id)
        if e is None:
            raise HTTPException(404, "unknown edge")
        er = {k: py(v) for k, v in e.items()}
        for k in ("countries", "source_groups"):
            er[k] = lst(e.get(k))
        er["design_mix"] = parse_json(e.get("design_mix_json"))
        cl = d.claims[d.claims.edge_id == edge_id].sort_values(["is_own_finding", "year"], ascending=[False, False])
        return {"edge": er, "cause": concept_out(e["cause_concept_id"]), "effect": concept_out(e["effect_concept_id"]),
                "claims": enrich_claims(cl, with_doi=True)}
    return memo(request, build)


@app.get("/api/concept/{concept_id}")
def concept(concept_id: str, request: Request):
    def build():
        d = D()
        cr = concept_out(concept_id)
        if cr is None:
            raise HTTPException(404, "unknown concept")
        def side(df):
            return records(df.sort_values("weight", ascending=False))
        return {"concept": cr, "out_edges": side(d.edges[d.edges.cause_concept_id == concept_id]),
                "in_edges": side(d.edges[d.edges.effect_concept_id == concept_id])}
    return memo(request, build)


SORTS = {"year": ("year", False), "-year": ("year", False), "year_asc": ("year", True),
         "page": ("page", True), "weight": ("_nsup", False)}


@app.get("/api/claims")
def claims(request: Request, limit: int = 50, offset: int = 0, sort: str = ""):
    def build():
        d = D()
        f = parse_filters(request.query_params)
        c = apply_filters(d.claims, f)
        if sort in SORTS:
            col, asc = SORTS[sort]
            c = c.sort_values([col, "claim_id"], ascending=[asc, True], na_position="last")
        limit_ = max(1, min(limit, 500))
        return {"total": len(c), "items": enrich_claims(c.iloc[offset: offset + limit_])}
    return memo(request, build)


@app.get("/api/papers")
def papers(request: Request, limit: int = 50, offset: int = 0):
    def build():
        d = D()
        f = parse_filters(request.query_params)
        p = d.papers
        if f:
            ids = set(apply_filters(d.claims, f).paper_id)
            if "q" in f:  # also match paper titles
                ids |= set(p.paper_id[p.title.fillna("").str.lower().str.contains(re.escape(f["q"]))])
                ids &= set(apply_filters(d.claims, {k: v for k, v in f.items() if k != "q"}).paper_id) \
                    if len(f) > 1 else ids
            p = p[p.paper_id.isin(ids)]
        p = p.sort_values(["year", "cited_by_count"], ascending=False, na_position="last")
        items = records(p.iloc[offset: offset + max(1, min(limit, 500))])
        for it in items:
            it["pdf_url"] = pdf_url(it["paper_id"])
        return {"total": len(p), "items": items}
    return memo(request, build)


@app.get("/api/paper/{paper_id}")
def paper(paper_id: str, request: Request):
    def build():
        d = D()
        if paper_id not in d.papers_by_id.index:
            raise HTTPException(404, "unknown paper")
        p = records(d.papers[d.papers.paper_id == paper_id])[0]
        return {"paper": p, "claims": enrich_claims(d.claims[d.claims.paper_id == paper_id].sort_values("page")),
                "datasets": records(d.datasets[d.datasets.paper_id == paper_id]), "pdf_url": pdf_url(paper_id)}
    return memo(request, build)


@app.get("/api/pdf/{paper_id}")
def pdf(paper_id: str):
    d = D()
    if paper_id not in d.papers_by_id.index:
        raise HTTPException(404, "unknown paper")
    rel = d.papers_by_id.at[paper_id, "pdf_relpath"]
    if not isinstance(rel, str) or not rel:
        raise HTTPException(404, "no PDF for this paper")
    path = (ROOT / rel).resolve()
    if PDF_ROOT not in path.parents or not path.is_file():
        raise HTTPException(404, "PDF file not available")
    return FileResponse(path, media_type="application/pdf", filename=f"{paper_id}.pdf",
                        content_disposition_type="inline")


# ----------------------------------------------------------------------------- data series
@app.get("/api/places")
def places(request: Request):
    def build():
        d = D()
        out = []
        for r in d.places.to_dict("records"):
            pid = r["place_id"]
            out.append({"place_id": pid, "name": r["name"], "country_iso3": r["country_iso3"], "lat": py(r["lat"]),
                        "lon": py(r["lon"]), "role": r["role"],
                        "has_ground_truth": bool((d.gt.place_id == pid).any()),
                        "has_cams": bool((d.aq.place_id == pid).any()),
                        "has_weather": bool((d.wx.place_id == pid).any()),
                        "has_fire": bool((d.fire.place_id == pid).any())})
        return out
    return memo(request, build)


SERIES_SRC = {"pm25_ground": ("gt", "pm25_ugm3"), "pm25_cams": ("aq", "pm25_ugm3"), "pm10_cams": ("aq", "pm10_ugm3"),
              "no2_cams": ("aq", "no2_ugm3"), "aod550": ("aq", "aod550"),
              "blh_mean_m": ("wx", "blh_mean_m"), "wind10m_mean_ms": ("wx", "wind10m_mean_ms"),
              "t2m_mean_c": ("wx", "t2m_mean_c"), "rh2m_mean_pct": ("wx", "rh2m_mean_pct"),
              "precip_sum_mm": ("wx", "precip_sum_mm"), "fire_count_100km": ("fire", "fire_count"),
              "frp_sum_mw_100km": ("fire", "frp_sum_mw")}


def place_series(pid: str) -> tuple[pd.DataFrame, dict]:
    d = D()
    if pid in d.series_cache:
        return d.series_cache[pid]
    frames, sources = [], {}
    for col, (tab, src_col) in SERIES_SRC.items():
        t = getattr(d, tab)
        t = t[t.place_id == pid]
        if tab == "gt":
            t = t.groupby("date", as_index=False)[src_col].mean()  # several sites per place: daily mean
        s = t.set_index("date")[src_col].rename(col)
        s = s[~s.index.duplicated()]
        frames.append(s)
        if "source_id" in t.columns and len(t):
            sources[col] = str(t.source_id.iloc[0])
    df = pd.concat(frames, axis=1, sort=True) if frames else pd.DataFrame()
    df = df.dropna(how="all")
    d.series_cache[pid] = (df, sources)
    return df, sources


@app.get("/api/series")
def series(request: Request, place_id: str):
    def build():
        d = D()
        pr = d.places[d.places.place_id == place_id]
        if pr.empty:
            raise HTTPException(404, "unknown place_id")
        df, sources = place_series(place_id)
        qp = request.query_params
        for key, op in (("from", "ge"), ("to", "le")):
            if qp.get(key):
                try:
                    ts = pd.Timestamp(qp[key])
                except ValueError:
                    raise HTTPException(422, f"bad {key} date")
                df = df[df.index >= ts] if op == "ge" else df[df.index <= ts]
        rows = []
        cols = list(df.columns)
        for idx, vals in zip(df.index, df.itertuples(index=False, name=None)):
            r = {"date": idx.strftime("%Y-%m-%d")}
            r.update({c: py(v) for c, v in zip(cols, vals)})
            rows.append(r)
        pl = pr.iloc[0]
        place = {"place_id": place_id, "name": pl["name"], "country_iso3": pl["country_iso3"],
                 "lat": py(pl["lat"]), "lon": py(pl["lon"]), "role": pl["role"]}
        return {"place": place, "rows": rows, "sources": sources}
    return memo(request, build)


@app.get("/api/standards")
def standards(request: Request):
    return memo(request, lambda: records(D().standards))


# ----------------------------------------------------------------------------- news
SMOG_RE = re.compile(r"\bsmog\b", re.I)


def news_daily() -> pd.DataFrame:
    d = D()
    with d.news_lock:
        if d.news is not None:
            return d.news
        cache = CACHE_DIR / "news_smog_daily.parquet"
        src = ROOT / "news" / "articles.parquet"
        if cache.exists() and (not src.exists() or cache.stat().st_mtime >= src.stat().st_mtime):
            d.news = pd.read_parquet(cache)
            return d.news
        a = pd.read_parquet(src, columns=["published_date", "title", "body_clean"])
        txt = a.title.fillna("") + "\n" + a.body_clean.fillna("")
        a["n_smog"] = txt.map(lambda s: 1 if SMOG_RE.search(s) else 0)
        a["date"] = pd.to_datetime(a.published_date, errors="coerce").dt.strftime("%Y-%m-%d")
        g = a.dropna(subset=["date"]).groupby("date").agg(n_articles=("n_smog", "size"), n_smog=("n_smog", "sum")).reset_index()
        g = g.sort_values("date").astype({"n_articles": "int64", "n_smog": "int64"})
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        g.to_parquet(cache, index=False)
        d.news = g
        return g


@app.get("/api/news/smog-mentions")
def smog_mentions(request: Request):
    def build():
        g = news_daily()
        qp = request.query_params
        if qp.get("from"):
            g = g[g.date >= qp["from"]]
        if qp.get("to"):
            g = g[g.date <= qp["to"]]
        return {"rows": records(g), "note": "Raw daily counts of Express Tribune articles whose title or body mentions "
                "'smog' (case-insensitive word match). A raw media signal, not an event count."}
    return memo(request, build)


# ----------------------------------------------------------------------------- sample chains
TARGET_RE = re.compile(r"pm[\s_-]?2[\s._-]?5(?![\d])|smog|haze", re.I)


def build_chains(k: int = 5) -> list[dict]:
    d = D()
    # Rule edges first; candidate edges (>=3 independent papers) fill in when rule edges are too few to chain.
    rules = d.edges[(d.edges.tier == "rule") | ((d.edges.tier == "candidate") & (d.edges.n_support >= 3))]
    targets = {cid for cid, cr in d.concept_rec.items()
               if TARGET_RE.search(f"{cid} {cr.get('label') or ''}")}
    inc = defaultdict(list)  # effect -> rule edges
    for e in rules.to_dict("records"):
        inc[e["effect_concept_id"]].append(e)
    cands = []

    def walk(node: str, path: list[dict], seen: set[str]):
        if len(path) >= 3:
            return
        for e in inc.get(node, []):
            s = e["cause_concept_id"]
            if s in seen:
                continue
            np_ = [e] + path
            w = float(np.prod([x["weight"] for x in np_]))
            cands.append((w, np_))
            walk(s, np_, seen | {s})
    for t in sorted(targets):
        walk(t, [], {t})
    def rank(x):
        w, p = x
        return (-(len(p) >= 2), -all(e["tier"] == "rule" for e in p), -w, [e["edge_id"] for e in p])
    cands.sort(key=rank)
    chosen, starts = [], set()
    for w, p in cands:  # prefer variety of starting concepts
        if p[0]["cause_concept_id"] in starts:
            continue
        starts.add(p[0]["cause_concept_id"])
        chosen.append((w, p))
        if len(chosen) >= k:
            break
    out = []
    for w, p in chosen:
        ids = [p[0]["cause_concept_id"]] + [e["effect_concept_id"] for e in p]
        out.append({"score": w, "nodes": [{"id": i, "label": (d.concept_rec.get(i) or {}).get("label", i),
                                          "category": py((d.concept_rec.get(i) or {}).get("category")),
                                          "iri": py((d.concept_rec.get(i) or {}).get("external_iri"))} for i in ids],
                    "edges": [{"id": e["edge_id"], "source": e["cause_concept_id"], "target": e["effect_concept_id"],
                               "direction": py(e["direction"]), "weight": py(e["weight"]), "tier": e["tier"],
                               "n_support": py(e["n_support"])} for e in p]})
    return out


@app.get("/api/sample-chain")
def sample_chain(request: Request):
    return memo(request, lambda: {"paths": build_chains()})


# ----------------------------------------------------------------------------- SPARQL
_PROLOGUE = re.compile(r"^\s*(?:#[^\n]*\n|\s+|(?:PREFIX\s+[^\s:]*:\s*<[^>]*>)|(?:BASE\s+<[^>]*>))*", re.I)
_EXEC = ThreadPoolExecutor(max_workers=4)


def check_readonly(query: str) -> None:
    body = query[_PROLOGUE.match(query).end():]
    kw = re.match(r"(SELECT|ASK)\b", body, re.I)
    if not kw:
        raise HTTPException(400, "only SELECT and ASK queries are allowed")
    if re.search(r"\b(INSERT|DELETE|LOAD|CLEAR|DROP|CREATE|COPY|MOVE|ADD)\b\s*(DATA|WHERE|\{|SILENT|GRAPH|<)", query, re.I) \
            and re.match(r"\s*(INSERT|DELETE|LOAD|CLEAR|DROP|CREATE|COPY|MOVE|ADD)\b", body, re.I):
        raise HTTPException(400, "update operations are not allowed")


def _term(t: Any) -> dict | None:
    import pyoxigraph as ox
    if t is None:
        return None
    if isinstance(t, ox.NamedNode):
        return {"type": "uri", "value": t.value}
    if isinstance(t, ox.BlankNode):
        return {"type": "bnode", "value": t.value}
    out = {"type": "literal", "value": t.value}
    if t.language:
        out["xml:lang"] = t.language
    elif t.datatype and t.datatype.value != "http://www.w3.org/2001/XMLSchema#string":
        out["datatype"] = t.datatype.value
    return out


@lru_cache(maxsize=256)
def run_sparql(query: str) -> bytes:
    import pyoxigraph as ox
    store = D().sparql_store
    if store is None:
        raise HTTPException(503, "no RDF store available")
    check_readonly(query)

    def go():
        try:
            res = store.query(query, use_default_graph_as_union=True)
        except (SyntaxError, ValueError) as e:
            raise HTTPException(400, f"SPARQL error: {e}")
        if isinstance(res, ox.QueryBoolean):
            return {"head": {}, "boolean": bool(res)}
        vars_ = [v.value for v in res.variables]
        rows = []
        for sol in islice(res, 1001):
            rows.append({v: _term(sol[v]) for v in vars_ if sol[v] is not None})
        truncated = len(rows) > 1000
        return {"head": {"vars": vars_}, "results": {"bindings": rows[:1000]}, "truncated": truncated}
    fut = _EXEC.submit(go)
    try:
        return orjson.dumps(fut.result(timeout=10))
    except FutTimeout:
        raise HTTPException(504, "query exceeded 10 s")


@app.post("/api/sparql")
async def sparql(request: Request):
    try:
        body = await request.json()
    except ValueError:
        raise HTTPException(400, "body must be JSON {query}")
    q = body.get("query") if isinstance(body, dict) else None
    if not isinstance(q, str) or not q.strip():
        raise HTTPException(400, "missing query")
    q = " ".join(q.split()) if "#" not in q else q.strip()
    return Response(run_sparql(q), media_type="application/sparql-results+json")


# ----------------------------------------------------------------------------- frontend
@app.get("/{full_path:path}")
def spa(full_path: str):
    """Serve the built frontend (checked per request) with SPA fallback to index.html for non-API paths."""
    if full_path.startswith("api/") or full_path == "api" or not (DIST / "index.html").is_file():
        raise HTTPException(404, "not found")
    target = (DIST / full_path).resolve()
    if full_path and DIST.resolve() in target.parents and target.is_file():
        return FileResponse(target)
    return FileResponse(DIST / "index.html")
