from collections import Counter
from pathlib import Path

from eval import metrics
from ui import results

ROOT = Path(__file__).resolve().parents[1]


def test_contest284_extends_the_previous_exam_in_submission_order():
    sets = results.load_golds()
    exam = sets["contest284_gold"]
    original = sets["contest254_gold"]
    assert exam[:254] == original
    assert len({g["question_id"] for g in exam}) == len({g["question"] for g in exam}) == len(exam) == 284
    assert Counter(g["type"] for g in exam) == {"answerable": 254, "out_of_scope": 16, "no_evidence": 14}
    questions = ROOT / "experiments/2026-11-25/submission-44/questions.txt"
    assert [g["question"] for g in exam[254:]] == questions.read_text(encoding="utf8").splitlines()
    assert results.BASELINE[0] == "contest284_gold"
    for n in (254, 284):
        records = [{"question_id": g["question_id"], "question": g["question"]} for g in exam[:n]]
        assert results.guess_gold(records, sets) == (f"contest{n}_gold", n)


def test_submission44_reviewed_answers_and_citation_sets():
    for seq, gold in enumerate(results.load_golds()["contest284_gold"][254:], 1):
        assert gold["question_id"] == f"D3-S44-{seq:02}"
        refusal = seq in (10, 11, 12)
        assert (gold["type"] == "no_evidence") == refusal
        for citations in gold.get("evidence_sets", [[]]):
            response = {"answer": gold["reference_answer"], "abstained": refusal, "evidence": citations}
            record = {"status": "OK", "response": response}
            row = metrics.grade_one(gold, record, {}, {})
            if refusal:
                assert row["abstention_ok"]
            else:
                assert row["answer"] == row["evidence"] == 1
            if seq == 28:
                for citation in citations:
                    response["evidence"] = [citation]
                    assert metrics.grade_one(gold, record, {}, {})["evidence"] == 0
