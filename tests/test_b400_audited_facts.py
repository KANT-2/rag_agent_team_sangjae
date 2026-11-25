"""PDF 기반으로 별도 작성한 정답/반례를 두 채점기의 실제 입력 형식으로 재생한다."""
from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "eval"))
from grade_qsg_selfcheck import judge
from metrics import evaluate, grade_one, load_jsonl


CASES = load_jsonl(ROOT / "tests" / "fixtures" / "brother400_facts.jsonl")


@pytest.mark.parametrize("edition", ["pdf", "contest"])
def test_independent_answers_and_counterexamples(edition):
    filename = "brother400_gold_all.jsonl" if edition == "pdf" else "brother400_contest_gold_all.jsonl"
    gold = load_jsonl(ROOT / "eval" / filename)
    assert len(CASES) == len({g["question_id"] for g in gold}) == 200
    assert [s["id"] for s in CASES] == [g["question_id"] for g in gold]
    failures = []
    for g, example in zip(gold, CASES):
        if g.get("exclude_reason") or g["type"] != "answerable":
            continue
        if edition == "contest":
            example = {**example, **example.get("contest", {})}
        for key, expected in (("correct", True), ("incorrect", False)):
            flat = {"answer": example[key], "evidence": example["evidence"]}
            actual = judge(g, flat)
            metrics = grade_one(g, {"response": flat}, {}, {})
            if (actual[0] != expected or metrics["answer"] != expected
                    or (expected and not (actual[1] and metrics["evidence"]))):
                failures.append((example["id"], key, actual))
    assert not failures, failures


def test_hit5_uses_same_spanning_chunk():
    gold = {"question_id": "B4-MI-S05", "type": "answerable", "key_any": [["148"]],
            "gold": [{"document_id": "MAN-INKJET-CVT830", "pdf_page": 459}]}
    chunk = "MAN-INKJET-CVT830#p458#13"
    meta = {chunk: {"document_id": "MAN-INKJET-CVT830", "pdf_page": 458, "page_span": [458, 459]}}
    assert judge(gold, {"answer": "148", "candidates": [chunk]}, meta)[2]
    assert grade_one(gold, {"response": {"answer": "148", "retrieved_chunk_ids": [chunk]}}, meta, {})["hit5"] == 1
    assert not judge(gold, {"answer": "148", "candidates": ["unknown"] * 5 + [chunk]}, meta)[2]


def test_b400_run_identity():
    gold = {"question_id": "B4-X", "question": "대상 모델은?", "type": "answerable", "gold": [], "key_any": [["T530"]]}
    good = {"question_id": "B4-X", "question": gold["question"], "response": {"answer": "T530"}}
    with pytest.raises(ValueError, match="중복"):
        evaluate([gold], [good, good])
    with pytest.raises(ValueError, match="원문"):
        evaluate([gold], [{**good, "question": "이전 판본 문구"}])
    with pytest.raises(ValueError, match="없는 ID"):
        evaluate([gold], [])
    with pytest.raises(ValueError):
        evaluate([gold], [{"request_id": "trace-B4-X", "response": {"answer": "T530"}}])
    assert evaluate([gold], [{"request_id": "arbitrary", "question": gold["question"], "response": good["response"]}])[1][0]["answer"] == 1

