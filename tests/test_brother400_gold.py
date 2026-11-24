"""Brother 4종 400문항 정답표·거절 문항 세트 점검 (eval/fix_brother400_gold.py, eval/make_refusal_gold.py)."""
import json
import re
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
    assert len(REFUSE) == 23 and len({r["question_id"] for r in REFUSE}) == 23
    ids = {r["question_id"] for r in REFUSE}
    assert not ids & {"RJ-N05", "RJ-N07", "RJ-N10"}              # 사양으로 부분 답 가능 → 뺌 (make_refusal_gold.EXCLUDED)
    assert {r["type"] for r in REFUSE} == {"no_evidence", "out_of_scope"}
    assert not {r["question"] for r in REFUSE} & {g["question"] for g in B400}
    for r in REFUSE:
        assert judge(r, run("제공된 설명서에서 근거를 찾지 못했습니다.", [], True))[0] is True
        assert judge(r, run("제공된 설명서에서 근거를 찾지 못했습니다.", [], False))[0] is False  # abstained=true만 거절


def test_exclude_reason_drops_question_from_scores():
    """H14(3D 프린팅)는 표에만 남기고 거절 분모에서 뺀다. 두 채점기가 같은 규칙."""
    import importlib.util
    holdout = [json.loads(l) for l in (ROOT / "eval" / "holdout_gold.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    h14 = next(g for g in holdout if g["question_id"] == "H14")
    assert h14["type"] == "no_evidence" and h14.get("exclude_reason")
    spec = importlib.util.spec_from_file_location("metrics", ROOT / "eval" / "metrics.py")
    metrics = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(metrics)
    negatives = [g for g in holdout if g["type"] != "answerable"]
    recs = [{"question_id": g["question_id"], "status": "OK", "error": None, "latency_ms": {"total": 1.0},
             "response": {"answer": "x", "abstained": False, "evidence": [], "retrieved_chunk_ids": []}} for g in negatives]
    s, rows = metrics.evaluate(negatives, recs)
    assert s["negative_n"] == len(negatives) - 1 and s["excluded_n"] == 1
    assert any(r["question_id"] == "H14" and r["excluded"] for r in rows)


def test_exclude_reason_in_qsg_grader(tmp_path, capsys):
    import grade_qsg_selfcheck
    gold = [{"question_id": "X1", "question": "q1", "type": "no_evidence", "gold": [], "key_any": []},
            {"question_id": "X2", "question": "q2", "type": "no_evidence", "gold": [], "key_any": [],
             "exclude_reason": "애매함"}]
    runs = [{"question_id": q, "question": f"q{i}", "answer": "a", "abstained": True, "evidence": [], "candidates": []}
            for i, q in ((1, "X1"), (2, "X2"))]
    (tmp_path / "g.jsonl").write_text("".join(json.dumps(g, ensure_ascii=False) + "\n" for g in gold), encoding="utf-8")
    (tmp_path / "r.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in runs), encoding="utf-8")
    grade_qsg_selfcheck.main(str(tmp_path / "g.jsonl"), str(tmp_path / "r.jsonl"))
    out = capsys.readouterr().out
    assert "올바른 거부 1/1" in out and "점수 제외 1문항" in out


def test_missing_abstained_is_false_per_day2_notice():
    """Day-2 공지: abstained가 빠지면 false(일반 답변). 정답형은 내용으로 채점하고, 거절형은 거절로 보지 않는다."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("metrics", ROOT / "eval" / "metrics.py")
    metrics = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(metrics)
    g = BY["B4-MI-V27"]
    r = {"answer": "ADF에는 최대 20매까지 넣을 수 있습니다.", "error": None, "candidates": [],
         "evidence": [{"document_id": MI, "pdf_page": 458}]}               # abstained 필드 없음
    assert judge(g, r)[:2] == (True, True)
    _, rows = metrics.evaluate([g], [{"question_id": g["question_id"], "status": "OK", "error": None,
                                      "latency_ms": {"total": 1.0}, "response": {**r, "retrieved_chunk_ids": []}}])
    assert (rows[0]["answer"], rows[0]["evidence"]) == (1, 1)
    assert judge(g, {**r, "abstained": True})[0] is False                 # 답할 수 있는데 true → 오답
    assert judge(REFUSE[0], {"answer": "근거를 찾지 못했습니다.", "evidence": []})[0] is False  # 빠지면 거절 아님


ML = "MAN-LASER-CVL2508"
CONTEST = {json.loads(l)["question_id"]: json.loads(l)
           for l in (ROOT / "eval" / "brother400_contest_gold.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()}


def test_mi_s02_model_value_pairs():
    """(상재님 검토) 잉크젯 p456: T530 계열 70노즐×3, T730 이상 210노즐×3. 값을 뒤집으면 탈락, 순서는 자유."""
    g = BY["B4-MI-S02"]
    ok = ["T530/535/536은 색별 70노즐×3, T730 이상은 색별 210노즐×3입니다.",
          "DCP-T730DW 이상은 210노즐×3이고, DCP-T530DW 계열은 70노즐×3입니다."]
    bad = ["T530/535/536은 색별 210노즐×3, T730 이상은 색별 70노즐×3입니다.",
           "DCP-T530DW/T535DW/T536DW와 DCP-T730DW 이상 모델은 각각 210노즐, 70노즐입니다."]
    assert all(judge(g, run(a, [(MI, 456)]))[0] for a in ok)
    assert not any(judge(g, run(a, [(MI, 456)]))[0] for a in bad)


def test_ql_v10_manual_pages_as_alternative():
    g = BY["B4-QL-V10"]
    ref = g["reference_answer"]
    assert judge(g, run(ref, [(QL, 1)]))[1] and judge(g, run(ref, [(ML, 627), (ML, 628)]))[1]
    assert not judge(g, run(ref, [(ML, 627)]))[1] and not judge(g, run(ref, [(ML, 628)]))[1]


def test_contest_gold():
    """대회 기준: 범위 밖 단독은 거절, 범위 밖 모델 이름·전용 값은 요구하지 않음."""
    assert len(CONTEST) == 400 and set(CONTEST) == set(BY)
    assert [q for q, c in CONTEST.items() if c["type"] != "answerable"] == ["B4-ML-S22"]
    assert judge(CONTEST["B4-ML-S22"], run("근거를 찾지 못했습니다.", [], True))[0] is True
    adf = "DCP-T730DW·DCP-T830DW·DCP-T835DW·MFC-T930DW는 80gsm 일반 용지 기준 ADF에 최대 20매까지 넣을 수 있습니다."
    assert judge(BY["B4-MI-S04"], run(adf, [(MI, 458)]))[0] is False      # PDF 독해: T735DW·T935DW도 요구
    assert judge(CONTEST["B4-MI-S04"], run(adf, [(MI, 458)]))[0] is True   # 대회 기준: 대상 모델만
    assert "11.9" not in json.dumps(CONTEST["B4-ML-S46"]["key_any"])     # MFC-L2880DWXL 전용 값
    assert CONTEST["B4-ML-V31"].get("exclude_reason")                    # Universal Print는 범위 밖 모델만
    for c in CONTEST.values():
        assert not any(re.search(r"L2920|T935|T735", k) for grp in c["key_any"] for k in grp), c["question_id"]


# ---- 11/24 400문항 원문 감사 반영 (eval/fix_brother400_gold.py 4절) ----

def test_number_keys_need_a_number_boundary():
    """'20매'가 '120매' 안에서, '30'이 'T530DW' 안에서 맞던 문제. 소수점·천 단위 뒤도 다른 수, 나열·문장 끝 마침표는 통과."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("metrics", ROOT / "eval" / "metrics.py")
    metrics = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(metrics)
    cases = [("20매", "최대 120매입니다", False), ("20매", "최대 20매입니다", True), ("30", "DCP-T530DW", False),
             ("250매", "1,250매", False), ("2019", "Server 2016, 2019, 2022", True),
             ("2m", "벗어납니다. 2m 이하", True), ("2.7", "입니다. 2.7인치", True), ("7", "2.7인치", False),
             ("USB 2.0", "USB 2.0 케이블", True)]
    for key, text, expected in cases:
        assert metrics.key_in(key, text) is expected, (key, text)
    assert judge(BY["B4-MI-V27"], run("ADF에는 최대 120매까지 넣을 수 있습니다.", [(MI, 458)]))[0] is False


def test_ml_v33_part_life_menu():
    g = BY["B4-ML-V33"]                                          # 레이저 528쪽: [기기 정보] > [부품 수명]
    assert judge(g, run(g["reference_answer"], [(ML, 528)]))[0] is True
    assert judge(g, run("[부품 수명]에서 드럼을, 토너 잔량은 토너 상태 표시에서 확인합니다.", [(ML, 528)]))[0] is False


def test_ml_s46_weight_pairs():
    ok = "MFC-L2805DW는 11.6kg, MFC-L2885DW는 11.8kg입니다. 폭 410mm, 높이 319mm, 깊이 399mm입니다."
    swapped = "MFC-L2805DW는 11.8kg, MFC-L2885DW는 11.6kg입니다. 폭 410mm, 높이 319mm, 깊이 399mm입니다."
    c = CONTEST["B4-ML-S46"]
    assert judge(c, run(ok, [(ML, 623)]))[:2] == (True, True)    # 대회 기준: 623쪽만으로 근거 충분
    assert judge(c, run(swapped, [(ML, 623)]))[0] is False
    assert judge(BY["B4-ML-S46"], run(swapped + " XL 11.9kg, 깊이 421mm", [(ML, 623), (ML, 624)]))[0] is False
    tail = " 폭 410mm, 높이 319mm, 깊이 399mm입니다."                # '각각' 형태는 순서가 맞을 때만
    assert judge(c, run("MFC-L2805DW와 MFC-L2885DW의 무게는 각각 11.6kg, 11.8kg입니다." + tail, [(ML, 623)]))[0] is True
    assert judge(c, run("MFC-L2885DW와 MFC-L2805DW는 각각 11.8kg, 11.6kg입니다." + tail, [(ML, 623)]))[0] is True
    assert judge(c, run("MFC-L2805DW와 MFC-L2885DW의 무게는 각각 11.8kg, 11.6kg입니다." + tail, [(ML, 623)]))[0] is False


def test_source_wording_and_pages():
    assert judge(BY["B4-ML-V23"], run("[지연된 팩스]에서 보낼 시간을 입력합니다.", [(ML, 161)]))[0] is True
    assert judge(BY["B4-MI-V29"], run(BY["B4-MI-V29"]["reference_answer"], [(MI, 42)]))[1] is True
    g = BY["B4-QI-S04"]                                          # 잉크젯 가이드 1쪽 '범주 5 이상'
    base = "10BASE-T/100BASE-TX용 스트레이트 범주 {} 이중 나선 케이블, DCP-T830DW/T835DW, MFC-T930DW/T935DW"
    assert judge(g, run(base.format("5 이상"), [(QI, 1)]))[0] is True
    assert judge(g, run(base.format("3 이상"), [(QI, 1)]))[0] is False
    g = BY["B4-QI-V30"]                                          # 수동 연결 2~4단계는 7쪽
    assert judge(g, run(g["reference_answer"], [(QI, 6)]))[1] is False
    assert judge(g, run(g["reference_answer"], [(QI, 6), (QI, 7)]))[1] is True


def test_inkjet_guide_steps_are_numbers():
    """잉크젯 가이드 단계 표시는 BrotherNum 글꼴 a~m(화면 ❶~⑬). 질문에는 화면에 보이는 숫자로 쓴다."""
    for g in B400:
        if g["question_id"].startswith("B4-QI-"):
            assert not re.search(r"(?<![A-Za-z0-9-])[a-m]\s*단계", g["question"]), g["question_id"]
    assert BY["B4-QI-S03"]["question"].startswith("1단계(제품 포장 풀기")
    assert BY["B4-QI-S30"]["question"].startswith("13단계(수동 무선 설정)")
    assert "3단계" in BY["B4-QL-S32"]["reference_answer"]          # 뒤쪽/앞쪽은 3단계 그림
