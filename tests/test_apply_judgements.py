"""14_apply_judgements must flag a missing judgement and an id not in the input, and cap rel>=2 with no pairs."""
import importlib.util, json
from pathlib import Path
import pandas as pd

SPEC = importlib.util.spec_from_file_location("aj", Path(__file__).resolve().parents[1] / "scripts/14_apply_judgements.py")

def _run(tmp_path, outs):
    aj = importlib.util.module_from_spec(SPEC); SPEC.loader.exec_module(aj)
    (tmp_path / "judge_input").mkdir(); (tmp_path / "judgements").mkdir()
    ins = [{"openalex_id": "W1", "title": "a", "abstract": "x"}, {"openalex_id": "W2", "title": "b", "abstract": "y"}]
    (tmp_path / "judge_input/batch_00.jsonl").write_text("\n".join(json.dumps(i) for i in ins))
    (tmp_path / "judgements/batch_00.jsonl").write_text("\n".join(json.dumps(o) for o in outs))
    pd.DataFrame({"openalex_id": ["W1", "W2"], "title": ["a", "b"], "venue_name": "v", "primary_bucket": "B01",
                  "tier": "core", "total": [50, 40], "s_relevance_stage_a": [10, 10]}).to_csv(tmp_path / "scored.csv", index=False)
    aj.SCORING = tmp_path
    return aj.main(), pd.read_csv(tmp_path / "judged.csv")

def test_missing_and_foreign_ids_fire(tmp_path):
    rc, _ = _run(tmp_path, [{"openalex_id": "W1", "rel": 3, "method": 2, "pairs": ["a -> b"]},
                            {"openalex_id": "W9", "rel": 1, "method": 1, "pairs": []}])
    assert rc == 1

def test_rel2_without_pairs_is_capped(tmp_path):
    rc, j = _run(tmp_path, [{"openalex_id": "W1", "rel": 2, "method": 2, "pairs": []},
                            {"openalex_id": "W2", "rel": 3, "method": 2, "pairs": ["wind -> PM2.5"]}])
    assert rc == 0
    assert j.set_index("openalex_id").loc["W1", "rel"] == 1 and j.set_index("openalex_id").loc["W2", "rel"] == 3
