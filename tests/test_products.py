import pytest

from app.products import all_targets, document_of, extract_products


def P(q):
    return extract_products(q).products


@pytest.mark.parametrize("q,expected", [
    ("MFC-L2805DW의 피크 소비 전력은 얼마입니까?", ["MFC-L2805DW"]),
    ("mfc l2805dw ADF 몇 장?", ["MFC-L2805DW"]),
    ("MFCL2805DW 토너 교체", ["MFC-L2805DW"]),
    ("L2805DW 용지 걸림", ["MFC-L2805DW"]),
    ("MFC-L2805 스캔", ["MFC-L2805DW"]),
    ("2805DW 무선 연결", ["MFC-L2805DW"]),
    ("ＭＦＣ－Ｌ２８０５ＤＷ 전각 표기", ["MFC-L2805DW"]),
    ("MFC–L2805DW en dash", ["MFC-L2805DW"]),
    ("T830 잉크 충전", ["DCP-T830DW"]),
    ("dcp-t530dw 무선 설정", ["DCP-T530DW"]),
    ("HL-L2464DW 토너 카트리지 교체 방법", ["HL-L2464DW"]),
])
def test_alias_forms(q, expected):
    assert P(q) == expected


def test_two_products_in_order_and_documents():
    m = extract_products("DCP-T835DW와 DCP-T830DW의 차이는?")
    assert m.products == ["DCP-T835DW", "DCP-T830DW"]
    assert m.documents == ["MAN-INKJET-CVT830"]
    m = extract_products("MFC-T930DW와 MFC-L2885DW 중 팩스 되는 것?")
    assert m.documents == ["MAN-INKJET-CVT830", "MAN-LASER-CVL2508"]


def test_similar_codes_are_not_confused():
    assert P("DCP-T830DW") == ["DCP-T830DW"]
    assert P("DCP-T835DW") == ["DCP-T835DW"]
    assert P("MFC-L2885DW") == ["MFC-L2885DW"]
    assert P("MFC-L2805DW") == ["MFC-L2805DW"]


def test_out_of_scope_siblings_reported_separately():
    m = extract_products("MFC-L2880DWXL과 MFC-L2880DW, MFC-L2805DW")
    assert m.products == ["MFC-L2805DW"]
    assert m.out_of_scope == ["MFC-L2880DWXL", "MFC-L2880DW"]


def test_day2_quick_setup_guide_siblings_are_out_of_scope():
    # 레이저 빠른 설정 가이드 표지에만 있는 형제 5종 — 못 알아보면 모델 없는 질문으로 일반 답변이 나간다
    for code in ("DCP-L2600D", "DCP-L2625DW", "MFC-L2806DW", "MFC-L2861DW", "MFC-L2886DW"):
        m = extract_products(f"{code} 언어 설정 방법")
        assert m.products == [] and m.out_of_scope == [code]
    assert extract_products("L2600D와 HL-L2464DW").out_of_scope == ["DCP-L2600D"]
    assert P("L2640 DPI 해상도") == ["DCP-L2640DW"]  # 접미사 D가 DPI를 먹지 않는다


def test_numbers_alone_are_not_models():
    assert P("ADF에 최대 50매, 80 g/m2, 2805장") == []
    assert P("용지 걸림이 발생했을 때 해결 방법") == []
    assert P("A4 용지 297mm") == []


def test_registry():
    assert len(all_targets()) == 10
    assert document_of("DCP-T530DW") == "MAN-INKJET-CVT830"
    assert document_of("MFC-L2885DW") == "MAN-LASER-CVL2508"


def test_bare_model_numbers_from_users():
    # 불친절한 사용자 질문: 모델 번호만 ('2805 종이 얼마나', '530 잉크 청소') — 사전의 모델 하나와만 맞을 때
    assert P("530 처음 잉크 청소 얼마나 걸림") == ["DCP-T530DW"]
    assert P("펌웨어 알림 설정 그거 930만 하는거임?") == ["MFC-T930DW"]
    assert P("2805랑 2885 차이") == ["MFC-L2805DW", "MFC-L2885DW"]
    assert extract_products("2880 모델").out_of_scope == ["MFC-L2880DW"]
    # 단위·수치는 모델이 아님
    for q in ("최대 2600매", "600 x 600 dpi", "2024년 모델", "1200 dpi", "2805장", "A4 297mm"):
        assert P(q) == [] and extract_products(q).out_of_scope == [], q
