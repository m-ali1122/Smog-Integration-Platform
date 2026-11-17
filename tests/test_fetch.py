import json
import sys
from pathlib import Path

import pymupdf
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lib.fetchlib import FetchError, Http, norm_text, pdf_links_from_html, title_score, validate_pdf
from lib.fetcher import Cand, Manifest, process_paper, try_candidate
import lib.fetcher as F

TITLE = "Impacts of Boundary-Layer Structure on PM2.5 – Fog/Haze Episodes (β-test)"


def make_pdf(path: Path, pages: int, text: str) -> Path:
    doc = pymupdf.open()
    for _ in range(pages):
        pg = doc.new_page()
        pg.insert_text((72, 100), text, fontsize=11)
    doc.save(path)
    doc.close()
    return path


def test_html_saved_as_pdf_rejected(tmp_path):
    p = tmp_path / "x.pdf"
    p.write_text("<html><body>Please sign in</body></html>")
    ok, reason, _ = validate_pdf(p, TITLE)
    assert not ok and reason == "not_pdf_magic"


def test_title_mismatch_rejected(tmp_path):
    p = make_pdf(tmp_path / "a.pdf", 4, "Totally unrelated study of marine sponge ecology in reefs")
    ok, reason, _ = validate_pdf(p, TITLE)
    assert not ok and reason == "title_mismatch"


def test_one_page_rejected(tmp_path):
    p = make_pdf(tmp_path / "b.pdf", 1, TITLE)
    ok, reason, n = validate_pdf(p, TITLE)
    assert not ok and reason.startswith("too_few_pages") and n == 1


def test_good_pdf_accepted_with_special_chars(tmp_path):
    p = make_pdf(tmp_path / "c.pdf", 3, "Impacts of Boundary-Layer Structure on PM2.5 - Fog/Haze Episodes (beta-test)")
    ok, reason, n = validate_pdf(p, TITLE)
    assert ok, reason


def test_norm_and_links():
    assert norm_text("A–B: PM₂.₅!") == norm_text("a b pm₂ ₅") or title_score("A–B PM", "a b pm") == 1
    html = '<meta name="citation_pdf_url" content="/x/paper.pdf"><a href="/other.pdf">'
    assert pdf_links_from_html(html, "https://ex.org/a")[0] == "https://ex.org/x/paper.pdf"


class FakeHttp(Http):
    def __init__(self, src: Path):
        self.src, self.calls = src, []
        from lib.fetchlib import HostLimiter
        self.limiter = HostLimiter(0)

    def get_json(self, url, params=None, headers=None, tries=4):
        self.calls.append(("json", url))
        return {}

    def download(self, url, dest, headers=None):
        self.calls.append(("dl", url))
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(self.src.read_bytes())
        return "pdf", url


def test_rerun_no_duplicate_downloads(tmp_path, monkeypatch):
    src = make_pdf(tmp_path / "src.pdf", 4, "Boundary layer height and PM2.5 in Lahore smog")
    monkeypatch.setattr(F.paths, "ROOT", tmp_path)
    corpus = tmp_path / "corpus"
    (corpus / "raw" / "fetch").mkdir(parents=True)
    man = Manifest(corpus / "manifest.csv", corpus / "pw.csv")
    http = FakeHttp(src)
    row = {"openalex_id": "W1", "doi": "10.1/x", "title": "Boundary layer height and PM2.5 in Lahore smog",
           "primary_bucket": "B01", "best_oa_pdf_url": "https://ex.org/a.pdf", "oa_urls": "[]"}
    o = process_paper(http, man, row, corpus / "pdfs", corpus / "raw" / "fetch")
    assert o["status"] == "ok" and (corpus / "pdfs/B01/W1.pdf").exists()
    # script-level rerun logic: ok ids are skipped
    assert man.latest()["W1"]["status"] == "ok"
    todo = [r for r in [row] if man.latest().get(r["openalex_id"], {}).get("status") != "ok"]
    assert todo == []
    assert sum(1 for c in http.calls if c[0] == "dl") == 1


def test_failed_url_cached_not_retried(tmp_path, monkeypatch):
    bad = tmp_path / "bad.pdf"
    bad.write_text("<html>login</html>")
    monkeypatch.setattr(F.paths, "ROOT", tmp_path)
    corpus = tmp_path / "corpus"
    (corpus / "raw" / "fetch").mkdir(parents=True)
    man = Manifest(corpus / "manifest.csv", corpus / "pw.csv")
    http = FakeHttp(bad)
    row = {"openalex_id": "W2", "doi": "", "title": "Some title about smog", "primary_bucket": "",
           "best_oa_pdf_url": "https://ex.org/b.pdf", "oa_urls": "[]"}
    process_paper(http, man, row, corpus / "pdfs", corpus / "raw" / "fetch")
    n1 = sum(1 for c in http.calls if c[0] == "dl")
    process_paper(http, man, row, corpus / "pdfs", corpus / "raw" / "fetch")
    assert sum(1 for c in http.calls if c[0] == "dl") == n1 == 1
    assert not list((corpus / "pdfs").rglob("*.pdf"))
    assert man.latest()["W2"]["failure_reason"] == "not_pdf_magic"


def test_extract_strips_controls_keeps_minus():
    import importlib.util
    spec = importlib.util.spec_from_file_location("x21", Path(__file__).resolve().parents[1] / "scripts/21_extract_text.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    t, n = m.clean("r = −0.4​ 1–3\x07\x00 ok")
    assert n == 3 and "−0.4" in t and "1–3" in t


def test_import_rejects_wrong_paper(tmp_path, monkeypatch):
    import importlib.util
    import pandas as pd
    spec = importlib.util.spec_from_file_location("x22", Path(__file__).resolve().parents[1] / "scripts/22_import_local_pdfs.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    monkeypatch.setattr(m.paths, "ROOT", tmp_path)
    cands = pd.DataFrame([{"openalex_id": "W9", "doi": "10.1234/abc", "title": "Boundary layer height and PM2.5 in Lahore smog", "primary_bucket": "B01"},
                          {"openalex_id": "W8", "doi": "10.1234/zzz", "title": "Another unrelated paper about monsoon rainfall", "primary_bucket": "B02"}])
    titles = [m.norm_text(t) for t in cands["title"]]
    corpus = tmp_path / "corpus"
    corpus.mkdir()
    man = Manifest(corpus / "manifest.csv", corpus / "pw.csv")
    # wrong paper: cites W9's DOI on page 1 but the text is about something else -> validation must fire
    bad = make_pdf(tmp_path / "bad.pdf", 4, "doi 10.1234/abc cooking recipes for pasta and sauces")
    ok, msg = m.import_one(bad, cands, titles, man, corpus / "pdfs")
    assert not ok and "title_mismatch" in msg and bad.exists()
    # right paper is imported by DOI
    good = make_pdf(tmp_path / "good.pdf", 4, "Boundary layer height and PM2.5 in Lahore smog doi:10.1234/abc")
    ok, msg = m.import_one(good, cands, titles, man, corpus / "pdfs")
    assert ok and (corpus / "pdfs/B01/W9.pdf").exists()
    assert man.latest()["W9"]["source_kind"] == "manual_import"
    # unknown paper: no match
    other = make_pdf(tmp_path / "o.pdf", 4, "Quantum chromodynamics lattice results for hadron masses")
    ok, msg = m.import_one(other, cands, titles, man, corpus / "pdfs")
    assert not ok and msg == "no_doi_no_title_match"


# ------------------------------------------------------------ transient vs paywalled
class StatusHttp(FakeHttp):
    """Every host answers with `status`; S2/OpenAlex JSON calls and downloads both raise FetchError."""
    def __init__(self, status: int):
        from lib.fetchlib import HostLimiter
        self.status, self.calls = status, []
        self.limiter = HostLimiter(0)

    def get_json(self, url, params=None, headers=None, tries=3):
        self.calls.append(("json", url))
        if "semanticscholar" in url or "openalex" in url or "ebi.ac.uk" in url:
            raise FetchError(f"http_{self.status}")
        return {}

    def download(self, url, dest, headers=None):
        self.calls.append(("dl", url))
        raise FetchError(f"http_{self.status}")


def _setup(tmp_path, monkeypatch):
    monkeypatch.setattr(F.paths, "ROOT", tmp_path)
    corpus = tmp_path / "corpus"
    (corpus / "raw" / "fetch").mkdir(parents=True)
    return corpus, Manifest(corpus / "manifest.csv", corpus / "pw.csv")


ROW = {"openalex_id": "W7", "doi": "10.1/t", "title": "Smog and boundary layer", "primary_bucket": "B01",
       "best_oa_pdf_url": "https://ex.org/p.pdf", "oa_urls": "[]", "total": "5"}


def test_429_is_failed_transient_not_paywalled_not_cached(tmp_path, monkeypatch):
    corpus, man = _setup(tmp_path, monkeypatch)
    o = process_paper(StatusHttp(429), man, ROW, corpus / "pdfs", corpus / "raw" / "fetch")
    assert o["status"] == "failed" and o["failure_reason"].startswith("transient:")
    assert "http_429" in o["failure_reason"]
    assert not (corpus / "pw.csv").exists()
    cache = json.loads((corpus / "raw" / "fetch" / "W7.json").read_text())
    assert cache["failed"] == {}                      # not remembered as a dead URL
    assert not list((corpus / "raw" / "s2").glob("*.json")) if (corpus / "raw" / "s2").exists() else True


def test_403_everywhere_is_paywalled(tmp_path, monkeypatch):
    corpus, man = _setup(tmp_path, monkeypatch)
    o = process_paper(StatusHttp(403), man, ROW, corpus / "pdfs", corpus / "raw" / "fetch")
    assert o["status"] == "paywalled"
    assert (corpus / "pw.csv").exists()


def test_s2_only_after_openalex_failed(tmp_path, monkeypatch):
    src = make_pdf(tmp_path / "src.pdf", 4, "Smog and boundary layer")
    corpus, man = _setup(tmp_path, monkeypatch)
    http = FakeHttp(src)
    o = process_paper(http, man, ROW, corpus / "pdfs", corpus / "raw" / "fetch")
    assert o["status"] == "ok"
    assert not any("semanticscholar" in c[1] for c in http.calls)


def test_retry_transient_flag_selects_and_reattempts(tmp_path, monkeypatch):
    import subprocess
    import pandas as pd
    corpus, man = _setup(tmp_path, monkeypatch)
    process_paper(StatusHttp(429), man, ROW, corpus / "pdfs", corpus / "raw" / "fetch")
    lat = man.latest()
    assert F.is_transient_row(lat["W7"])
    # legacy bad row: paywalled with an http_429 in the reason
    assert F.is_transient_row({"status": "paywalled", "failure_reason": "no_source;s2_candidates:http_429"})
    assert not F.is_transient_row({"status": "paywalled", "failure_reason": "http_403"})
    assert not F.is_transient_row({"status": "ok", "failure_reason": ""})
    # rerun re-attempts it and it succeeds this time; paywalled list entry removed
    man.add_paywalled({"openalex_id": "W7", "doi": "10.1/t", "title": "x", "total": "5"})
    man.add_paywalled({"openalex_id": "W9", "doi": "10.1/z", "title": "y", "total": "1"})
    man.remove_paywalled(["W7"])
    assert "10.1/t" not in (corpus / "paywalled_dois.txt").read_text() and "10.1/z" in (corpus / "paywalled_dois.txt").read_text()
    src = make_pdf(tmp_path / "src.pdf", 4, "Smog and boundary layer")
    http = FakeHttp(src)
    todo = [r for r in [ROW] if F.is_transient_row(man.latest().get(r["openalex_id"], {}))]
    assert todo
    o = process_paper(http, man, ROW, corpus / "pdfs", corpus / "raw" / "fetch")
    assert o["status"] == "ok"


def test_http_retry_honours_retry_after(monkeypatch):
    import httpx
    from lib.fetchlib import HostLimiter
    seen = []
    class H(Http):
        def __init__(self):
            self.limiter = HostLimiter(0)
            n = {"i": 0}
            def handler(req):
                n["i"] += 1
                if n["i"] < 3:
                    return httpx.Response(429, headers={"Retry-After": "7"})
                return httpx.Response(200, json={"ok": 1})
            self.client = httpx.Client(transport=httpx.MockTransport(handler))
    h = H()
    monkeypatch.setattr(h.limiter, "penalize", lambda host, s: seen.append(s))
    assert h.get_json("https://api.semanticscholar.org/x") == {"ok": 1}
    assert seen == [7.0, 7.0]
    class Always429(H):
        def __init__(self):
            super().__init__()
            self.client = httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(429, headers={"Retry-After": "500"})))
    h2 = Always429()
    monkeypatch.setattr(h2.limiter, "penalize", lambda host, s: seen.append(s))
    with pytest.raises(FetchError) as ei:
        h2.get_json("https://api.semanticscholar.org/x")
    assert ei.value.reason == "http_429" and max(seen) == 60.0


def _multi_pdf(path: Path, pages: list[str]) -> Path:
    doc = pymupdf.open()
    for t in pages:
        doc.new_page().insert_text((72, 100), t, fontsize=10)
    doc.save(path)
    doc.close()
    return path


def test_supplement_only_rejected(tmp_path):
    t = "Impacts of Boundary-Layer Structure on PM2.5 - Fog/Haze Episodes (beta-test)"
    p = _multi_pdf(tmp_path / "si.pdf", [f"Supporting Information\n{t}\nFigure S1. Map of sites.\nTable S1. Data.",
                                         "Figure S2. Wind roses. See Table S2.", "Table S3. Coefficients. Figure S3."])
    ok, reason, _ = validate_pdf(p, TITLE)
    assert not ok and reason == "supplement_only"
    p2 = _multi_pdf(tmp_path / "si2.pdf", [f"S1\n{t}\nFigure S1.", "Figure S2.", "Table S3."])
    assert validate_pdf(p2, TITLE)[1] == "supplement_only"


def test_main_paper_with_si_footer_not_rejected(tmp_path):
    t = "Impacts of Boundary-Layer Structure on PM2.5 - Fog/Haze Episodes (beta-test)"
    p = _multi_pdf(tmp_path / "main.pdf", [
        f"{t}\nAbstract. Boundary layer study.\nSupporting Information available: see journal website.",
        "As shown in Fig. 1 and Fig. 2, PM2.5 rises. Table 1 lists sites.",
        "Fig. 3 and Figure 4 show inversion. Fig. 5 shows haze. Supplementary Figure S1."])
    ok, reason, _ = validate_pdf(p, TITLE)
    assert ok, reason


def test_fetcher_skips_si_candidate_and_tries_next(tmp_path, monkeypatch):
    t = TITLE
    si = _multi_pdf(tmp_path / "si_src.pdf", [f"Supplementary Information\n{t}\nFigure S1.", "Figure S2.", "Table S1."])
    main = make_pdf(tmp_path / "main_src.pdf", 3, "Impacts of Boundary-Layer Structure on PM2.5 - Fog/Haze Episodes (beta-test) Fig. 1 Fig. 2 Fig. 3 Fig. 4")

    class H:
        def download(self, url, dest, headers=None, tries=3):
            import shutil
            import shutil
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(si if "si" in url else main, dest)
            return "pdf", url
    c1, c2 = Cand("http://x/si.pdf", "repository", "unknown", ""), Cand("http://x/main.pdf", "repository", "unknown", "")
    dest = tmp_path / "out" / "W1.pdf"
    r1 = try_candidate(H(), c1, dest, t)
    assert not r1[0] and r1[1] == "supplement_only" and not dest.exists()
    assert try_candidate(H(), c2, dest, t)[0] and dest.exists()
