"""정답표 점검 (eval/check_gold.py). 가짜 페이지로 각 점검 규칙을 확인한다."""
from eval.check_gold import check_row, fact_terms, question_terms, values_in

T = {"DCP-T530DW", "MFC-L2805DW", "HL-L2464DW"}
D = "MAN-X"


def row(question, facts, pages, products=("DCP-T530DW",)):
    return {"question_id": "Q", "question": question, "type": "answerable", "products": list(products),
            "gold": [{"document_id": D, "pdf_page": p, "role": "value"} for p in pages], "key_facts": facts}


def levels(findings, word):
    return [f.level for f in findings if word in f.message]


def test_values_and_terms():
    assert values_in("최대 150매, 80gsm 일반 용지") == [("150", "매"), ("80", "gsm")]
    assert values_in("LpAm = 49 dB (A)") == [("49", "dB(A)")]
    assert "암호" in question_terms("MFC-L2805DW 웹 관리 기본 비밀번호가 뭐예요?")  # 설명서식 표현
    strong, words = fact_terms("기본 암호는 제품 뒷면 'Pwd' 표시")
    assert "Pwd" in strong and "뒷면" in words


def test_value_missing_from_gold_page_is_error():
    pages = {D: ["Home > 사양\n용지함 최대 용지 용량 최대 150매", "Home > 기타\n관계없는 쪽"]}
    f = check_row(row("DCP-T530DW 용지함 몇 장?", ["최대 150매"], [2]), pages, T)
    assert "ERROR" in levels(f, "'150매'")


def test_same_value_on_other_page_is_alternate_candidate():
    # H01 유형: p1(본문 표)만 정답표에 있고 p3(사양표)에도 같은 값
    pages = {D: ["Home > 용지함 용량\n용지함 매수: 150", "Home > 다른 절\n토너", "Home > 사양\n용지함 최대 용지 용량 최대 150매"]}
    f = check_row(row("DCP-T530DW 용지함에 최대 몇 장?", ["최대 150매"], [1]), pages, T)
    alt = [x for x in f if "정답표에 없는 페이지" in x.message]
    assert alt and any("p3" in d for d in alt[0].detail)


def test_text_fact_on_other_page_and_broad_fact():
    # P18 유형: 'Pwd' 문장이 다른 쪽에도 있음
    pages = {D: ["Home > 웹 기반 관리 > 기본 암호\n기본 암호는 제품 뒷면에 있으며 \"Pwd\"로 표시되어 있습니다.",
                 "Home > 제품 설정 > 제품 암호 확인\n기본 암호는 제품 뒷면에 있으며 \"Pwd\"로 표시되어 있습니다."]}
    f = check_row(row("MFC-L2805DW 웹 관리 기본 비밀번호가 뭐예요?", ["기본 암호는 제품 뒷면 'Pwd' 표시", "용지함 용량"],
                      [1], ("MFC-L2805DW",)), pages, T)
    alt = [x for x in f if "같은 내용이" in x.message]
    assert alt and "p2" in alt[0].detail[0]
    assert levels(f, "너무 넓어요") == ["WARN"]


def test_continuation_page_and_other_values():
    # P19 유형: 정답 쪽의 표가 다음 쪽으로 이어짐 / 같은 단위 다른 값(조건 차이)
    pages = {D: ["Home > 오류 메시지\n[스캔 불가] 기계적인 문제 • 대기 30 dB 인쇄 49 dB", "제품을 껐다가 다시 켜십시오.",
                 "Home > 다음 절\n다른 내용"]}
    f = check_row(row("MFC-L2805DW 스캔 불가가 떠요", ["인쇄 49 dB"], [1], ("MFC-L2805DW",)), pages, T)
    assert levels(f, "같은 절의 이어짐") == ["INFO"]
    assert any("30dB" in d for x in f if "다른 값" in x.message for d in x.detail)


def test_condition_value_is_not_alternate_candidate():
    pages = {D: ["Home > 사양\n저소음 25 °C에서 약 270 W", "Home > 다른 사양\n소비 전력 25 °C에서 약 470 W"]}
    f = check_row(row("MFC-L2805DW 저소음 모드 소비 전력?", ["25°C에서 약 270 W"], [1], ("MFC-L2805DW",)), pages, T)
    assert not [x for x in f if "'25°C'" in x.message]
