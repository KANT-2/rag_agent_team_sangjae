"""Brother 4종 400문항 정답표·거절 문항 세트 점검 (eval/fix_brother400_gold.py, eval/make_refusal_gold.py)."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "eval"))
from grade_qsg_selfcheck import judge  # noqa: E402

B400 = [json.loads(l) for l in (ROOT / "eval" / "brother400_gold.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
REFUSE = [json.loads(l) for l in (ROOT / "eval" / "brother_refusal_gold.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
BY = {g["question_id"]: g for g in B400}
MI, QI, QL = "MAN-INKJET-CVT830", "QSG-INKJET-CVT830", "QSG-LASER-CVL2480"


def run(answer, pages=(), abstained=False):
    return {"answer": answer, "abstained": abstained, "error": None, "candidates": [],
            "evidence": [{"document_id": d, "pdf_page": p} for d, p in pages]}


def test_shape():
    assert len(B400) == 400 and len(BY) == 400
    assert all(g["type"] == "answerable" for g in B400)          # PDF 독해 세트: 거절은 별도 세트
    assert {g["contest_scope"] for g in B400} == {"in", "mixed", "out"}
    assert [g["question_id"] for g in B400 if g["contest_scope"] == "out"] == ["B4-ML-S22"]
    assert BY["B4-ML-S46"]["contest_scope"] == "mixed"           # 'L2800DW~L2920DW' 범위 안에 대상 모델


def test_reference_answers_pass_with_their_evidence():
    for g in B400:
        pages = [(x["document_id"], x["pdf_page"]) for x in (g["evidence_sets"][0] if g.get("evidence_sets") else g["gold"])]
        ans, ev, _, why = judge(g, run(g["reference_answer"], pages))
        assert ans and ev, (g["question_id"], why)


def test_fixed_evidence_pages():
    g = BY["B4-MI-V27"]                                          # ADF 20매는 458쪽 (64쪽은 넣는 방법뿐)
    assert judge(g, run("최대 20매", [(MI, 64)]))[1] is False
    assert judge(g, run("최대 20매", [(MI, 458)]))[1] is True
    g = BY["B4-MI-V07"]                                          # 청소 시작 조작은 398쪽
    assert judge(g, run(g["reference_answer"], [(MI, 397)]))[1] is False
    assert judge(g, run(g["reference_answer"], [(MI, 397), (MI, 398)]))[1] is True


def test_fixed_keys_follow_source_wording():
    ans = "스트레이트 쓰루 카테고리 5(이상) 이중 나선 케이블을 사용하십시오."   # 레이저 가이드 1쪽 원문
    assert judge(BY["B4-QL-V10"], run(ans, [(QL, 1)]))[0] is True
    assert judge(BY["B4-QL-V10"], run("스트레이트 카테고리 5 이중 나선 케이블", [(QL, 1)]))[0] is False  # '이상' 빠짐
    move = "잉크 탱크 캡을 단단히 닫고 원래 포장재로 포장하세요. 제품을 기울이거나 뒤집지 마십시오."
    assert judge(BY["B4-MI-V46"], run(move, [(MI, 408)]))[0] is True


def test_wrong_answers_fail():
    g = BY["B4-QI-S13"]                                          # 가이드 3쪽: QR 화면 ◀, [제품에서 설정] ▶
    assert judge(g, run("QR 코드 화면에서 ◀을, [제품에서 설정] 화면에서 ▶을 누릅니다.", [(QI, 3)]))[0] is True
    assert judge(g, run("QR 코드 화면에서 ▶을, [제품에서 설정] 화면에서 ◀을 누릅니다.", [(QI, 3)]))[0] is False
    g = BY["B4-QL-V10"]                                          # 다른 PDF의 같은 쪽 번호는 근거 아님
    assert judge(g, run(g["reference_answer"], [(QI, 1)]))[1] is False


def test_refusal_set():
    assert len(REFUSE) == 26 and len({r["question_id"] for r in REFUSE}) == 26
    assert {r["type"] for r in REFUSE} == {"no_evidence", "out_of_scope"}
    assert not {r["question"] for r in REFUSE} & {g["question"] for g in B400}
    for r in REFUSE:
        assert judge(r, run("제공된 설명서에서 근거를 찾지 못했습니다.", [], True))[0] is True
        assert judge(r, run("제공된 설명서에서 근거를 찾지 못했습니다.", [], False))[0] is False  # abstained=true만 거절
