"""Replay the seven archived runs against both revisions without API calls."""
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
from eval.metrics import grade_one, load_jsonl


def by_id(rows):
    result = {row["question_id"]: row for row in rows}
    assert len(result) == len(rows)
    return result


def tally(rows):
    answers = [r for r in rows if r["answerable"]]
    assert all(r["answer"] in (0, 1) for r in answers), "미완료 의미 검토"
    return dict(n=len(rows), a=len(answers), hit=sum(r["hit5"] for r in answers),
                answer=sum(r["answer"] for r in answers), cite=sum(r["evidence"] for r in answers),
                both=sum(r["answer"] * r["evidence"] for r in answers),
                refused=sum(r["abstention_ok"] for r in rows if not r["answerable"]))


def main():
    gold_path = "eval/contest254_gold.jsonl"
    original = subprocess.check_output(["git", "show", f"a3c3937:{gold_path}"], cwd=ROOT)
    old = by_id(list(map(json.loads, original.splitlines())))
    new = by_id(load_jsonl(ROOT / gold_path))
    assert old.keys() == new.keys()
    assert {k for k in old if old[k]["question"] != new[k]["question"]} == {"B4-QI-S31"}
    spans = json.loads((HERE / "page-spans.json").read_text(encoding="utf8"))
    summaries = json.loads((HERE / "scores.json").read_text(encoding="utf8"))
    for run in dict.fromkeys(s["run"] for s in summaries):
        full = run == "contest254-once"
        folder = HERE if full else HERE.parent / "v5-224-compare" / "runs"
        manual = json.loads((HERE / f"{run}-manual.json").read_text(encoding="utf8"))
        meta = spans["v4133" if run.startswith("v4133") else "v5"]
        scored = {}
        for rec in load_jsonl(folder / f"{run}.jsonl"):
            k = rec.get("question_id") or rec["request_id"]
            assert k not in scored and old[k]["question"] == rec["question"]
            scored[k] = (grade_one(old[k], rec, meta, {}), grade_one(new[k], rec, meta, manual))
        assert scored.keys() == {k for k in old if full or not k.startswith("D2-S39-")}
        for s in (s for s in summaries if s["run"] == run):
            chosen = [pair for k, pair in scored.items() if s["subset"] == "전체"
                      or (s["subset"] == "#39") == k.startswith("D2-S39-")]
            before, after = (tally(rows) for rows in zip(*chosen))
            assert (before, after) == (s["old"], s["new"]), (run, s["subset"], before, after)
            print(run, s["subset"], f"{before['both']} -> {after['both']}/{after['a']}")


if __name__ == "__main__":
    main()
