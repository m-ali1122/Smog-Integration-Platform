import importlib.util
import json
from pathlib import Path

import pandas as pd

spec = importlib.util.spec_from_file_location("ingest", Path(__file__).resolve().parents[1] / "scripts" / "50_news_ingest.py")
ing = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ing)

HDR = "Unnamed: 0,Header,Summary,Detail,Link,Category,CreationDate,Pic_url\n"


def mk(root: Path, day: str, section: str, content: str | bytes) -> None:
    p = root / day[:4] / day
    p.mkdir(parents=True, exist_ok=True)
    (p / f"{section}.csv").write_bytes(content if isinstance(content, bytes) else content.encode())


def row(i, link, body="Smog covers Lahore today and the city is choked badly. " * 3, date="2024-11-05"):
    return f'{i},"T{i}","S","{body}\nPublished in The Express Tribune, November 5th, 2024.\n",{link},c,{date},\n'


def test_duplicate_url_with_query_collapses(tmp_path):
    root, out = tmp_path / "in", tmp_path / "out"
    mk(root, "2024-11-05", "national", HDR + row(0, "https://tribune.com.pk/story/1/a/"))
    mk(root, "2024-11-06", "business", HDR + row(0, "HTTPS://Tribune.com.pk/story/1/a?utm=x#frag", body="different body " * 10))
    rep = ing.build(root, out)
    df = pd.read_parquet(out / "articles.parquet")
    assert len(df) == 1 and rep["dup_url_dropped"] == 1
    assert df.sections.iloc[0].tolist() == ["business", "national"]
    assert df.section.iloc[0] == "national"
    assert df.url.iloc[0] == "https://tribune.com.pk/story/1/a"
    assert not df.body_clean.iloc[0].endswith("2024.")  # boilerplate stripped
    assert "Published in The Express Tribune" in df.body.iloc[0]


def test_malformed_row_and_file_counted_not_dropped(tmp_path):
    root, out = tmp_path / "in", tmp_path / "out"
    mk(root, "2024-11-05", "national", HDR + row(0, "https://tribune.com.pk/story/2/b") + "1,onlythree,fields\n")
    mk(root, "2024-11-05", "back", "")
    mk(root, "2024-11-05", "front", "a,b,c\n1,2,3\n")
    rep = ing.build(root, out)
    assert rep["rows_bad"] == 1 and rep["files_bad"] == 2 and rep["articles_out"] == 1
    br = pd.read_csv(out / "bad_rows.csv")
    assert len(br) == 1 and "3 fields" in br.reason.iloc[0]
    bf = pd.read_csv(out / "bad_files.csv")
    assert set(bf.reason) == {"empty file", "unexpected header ['a', 'b', 'c']"}


def test_article_id_stable_and_deterministic(tmp_path):
    root = tmp_path / "in"
    mk(root, "2024-11-05", "national", HDR + row(0, "https://tribune.com.pk/story/3/c") + row(1, "https://tribune.com.pk/story/4/d", body="x" * 80))
    ing.build(root, tmp_path / "o1")
    ing.build(root, tmp_path / "o2")
    a, b = (pd.read_parquet(tmp_path / o / "articles.parquet") for o in ("o1", "o2"))
    pd.testing.assert_frame_equal(a, b)
    assert a.article_id.iloc[0] == ing.article_id("http://www.tribune.com.pk/story/3/c/?x=1")
    assert len(a.article_id.iloc[0]) == 40


def test_seven_column_variant_and_date_fallback_and_latin1(tmp_path):
    root, out = tmp_path / "in", tmp_path / "out"
    mk(root, "2025-05-01", "national",
       "Unnamed: 0,Header,Summary,Detail,Link,Category,CreationDate\n0,T,S,body caf\xe9 here,https://tribune.com.pk/story/5/e,c,garbage\n".encode("latin-1"))
    rep = ing.build(root, out)
    df = pd.read_parquet(out / "articles.parquet")
    assert df.date_source.iloc[0] == "folder" and df.published_date.iloc[0] == "2025-05-01"
    assert rep["encodings"] == {"cp1252": 1} and "café" in df.body.iloc[0]


def test_body_duplicate_dropped(tmp_path):
    root, out = tmp_path / "in", tmp_path / "out"
    b = "Same syndicated text. " * 10
    mk(root, "2024-11-05", "national", HDR + row(0, "https://tribune.com.pk/story/6/f", body=b) + row(1, "https://tribune.com.pk/story/7/g", body=b))
    rep = ing.build(root, out)
    assert rep["dup_body_dropped"] == 1 and rep["articles_out"] == 1
