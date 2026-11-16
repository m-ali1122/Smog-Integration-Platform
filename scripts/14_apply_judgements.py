"""Validate stage-B judge outputs against their inputs and merge them into the scoring.

Writes corpus/scoring/judged.csv (one row per judged paper) and prints a summary.
Consistency rule (decision 0001 amendment): rel >= 2 requires at least one stated
driver -> outcome pair; otherwise rel is capped at 1 (`rel_capped` = True).
Final s_relevance = s_relevance_stage_a (<= 15, unscaled) + rel * 5.
"""
from __future__ import annotations
import json, sys
from pathlib import Path
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lib.paths import SCORING  # noqa: E402

def load_jsonl(p: Path) -> list[dict]:
    return [json.loads(l) for l in p.read_text().splitlines() if l.strip()]

def main() -> int:
    problems, rows = [], []
    for inp in sorted((SCORING / "judge_input").glob("batch_*.jsonl")):
        out = SCORING / "judgements" / inp.name
        ins = load_jsonl(inp)
        outs = load_jsonl(out) if out.exists() else []
        if len(ins) != len(outs):
            problems.append(f"{inp.name}: {len(ins)} inputs vs {len(outs)} outputs")
        by_id = {o.get("openalex_id"): o for o in outs}
        for r in ins:
            o = by_id.get(r["openalex_id"])
            if o is None:
                problems.append(f"{inp.name}: missing {r['openalex_id']}"); continue
            rel, meth, pairs = o.get("rel"), o.get("method"), o.get("pairs") or []
            if rel not in (0, 1, 2, 3) or meth not in (0, 1, 2, 3):
                problems.append(f"{inp.name}: bad values {r['openalex_id']}"); continue
            capped = rel >= 2 and len(pairs) == 0
            rows.append({"openalex_id": r["openalex_id"], "batch": inp.stem, "rel_raw": rel,
                         "rel": 1 if capped else rel, "rel_capped": capped, "method_judge": meth,
                         "pairs": json.dumps(pairs, ensure_ascii=False), "reason": o.get("reason", ""),
                         "abstract_source": r.get("abstract_source")})
        extra = set(by_id) - {r["openalex_id"] for r in ins}
        if extra:
            problems.append(f"{inp.name}: {len(extra)} ids not in input: {sorted(extra)[:3]}")
    j = pd.DataFrame(rows)
    sc = pd.read_csv(SCORING / "scored.csv")
    j = j.merge(sc[["openalex_id", "title", "venue_name", "primary_bucket", "tier", "total",
                    "s_relevance_stage_a"]], on="openalex_id", how="left")
    j["s_relevance_final"] = j["s_relevance_stage_a"].clip(upper=15) + j["rel"] * 5
    j = j.sort_values(["rel", "total"], ascending=False)
    j.to_csv(SCORING / "judged.csv", index=False)
    print("judged", len(j), "| problems", len(problems))
    for p in problems[:20]: print("  PROBLEM", p)
    print("rel_raw", j.rel_raw.value_counts().sort_index().to_dict())
    print("rel (after cap)", j.rel.value_counts().sort_index().to_dict(), "| capped", int(j.rel_capped.sum()))
    print("rel>=2 by tier", j[j.rel >= 2].tier.value_counts().to_dict())
    print("rel>=2 by bucket", j[j.rel >= 2].primary_bucket.value_counts().to_dict())
    return 1 if problems else 0

if __name__ == "__main__":
    raise SystemExit(main())
