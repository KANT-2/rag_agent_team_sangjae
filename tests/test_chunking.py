from ingest import chunking as ck

LASER = "MAN-LASER-CVL2508"
INKJET = "MAN-INKJET-CVT830"


def test_parse_page_wrapped_related_models_and_printed_page():
    text = "\n".join([
        "Home > 페이지 프린트 방식 > 문서 공급 > 자동 문서 공급장치(ADF)에 문서를 넣습니다.",
        "자동 문서 공급장치(ADF)에 문서를 넣습니다.",
        "관련 모델: DCP-L2640DW/MFC-L2800DW/MFC-L2805DW/MFC-L2820DW/MFC-L2885DW/",
        "MFC-L2880DW/MFC-L2880DWXL/MFC-L2920DW",
        "최대 50매",
        "45",
    ])
    head = ck.parse_page(text)
    assert head.title == "자동 문서 공급장치(ADF)에 문서를 넣습니다."
    assert head.printed_page == 45
    assert "MFC-L2920DW" in head.related_raw and len(head.related_raw) == 8
    assert head.body_lines == ["최대 50매"]


def test_parse_page_joins_wrapped_breadcrumb():
    text = "\n".join([
        "Home > 인쇄 > 용지함에 낱장 용지 또는 Photo 2L 용",
        "지 넣기",
        "용지함에 낱장 용지 또는 Photo 2L 용지 넣기",
        "본문",
    ])
    head = ck.parse_page(text)
    assert head.breadcrumb == "Home > 인쇄 > 용지함에 낱장 용지 또는 Photo 2L 용지 넣기"
    assert head.title == "용지함에 낱장 용지 또는 Photo 2L 용지 넣기"


def test_continuation_page_has_no_breadcrumb():
    head = ck.parse_page("이어지는 본문\n46")
    assert head.breadcrumb is None and head.body_lines == ["이어지는 본문"] and head.printed_page == 46


def test_resolve_models_section_list_ancestor_and_chapter_default():
    ancestors = {}
    models, basis = ck.resolve_models(LASER, "Home > 스캔 > A", "A", ["MFC-L2805DW", "MFC-L2880DW"], ancestors)
    assert (models, basis) == (["MFC-L2805DW"], "section_model_list")
    ancestors["Home > 스캔 > A"] = models
    assert ck.resolve_models(LASER, "Home > 스캔 > A > B", "B", None, ancestors) == (["MFC-L2805DW"], "ancestor_model_list")
    # 줄 없는 레이저 복사 절: v4.6부터 HL-L2464DW 포함 (HL도 스캐너·복사 있음, 레이저 p18~19 제어판)
    models, basis = ck.resolve_models(LASER, "Home > 복사 > 양면 복사", "양면 복사", None, {})
    assert basis == "chapter_default" and models == ck.TARGETS[LASER]
    # 팩스 장은 MFC만
    assert ck.chapter_default(INKJET, "Home > 팩스 > 팩스 보내기", None) == ["MFC-T930DW"]
    assert ck.chapter_default(INKJET, "Home > 문제 해결 > 수신 팩스 인쇄 (팩스 기능이 있는 모델의 경우)", None) == ["MFC-T930DW"]
    assert ck.chapter_default(INKJET, "Home > 인쇄 > 사진 인쇄", None) == ck.TARGETS[INKJET]


def test_split_body_respects_limits_and_boundaries():
    lines = [f"{i}. 단계 설명 " + "가" * 80 for i in range(1, 40)]
    pieces = ck.split_body(lines, target=300, limit=500)
    assert len(pieces) > 1
    assert all(len(p) <= 500 for p in pieces)
    assert all(p.split("\n")[0][0].isdigit() for p in pieces)  # 번호 절차 앞에서 끊음
    assert "\n".join(pieces).split("\n") == lines  # 글자를 잃지 않음


def test_split_groups_laser_and_inkjet_styles():
    laser = "• (HL-L2464DW/DCP-L2605DW/MFC-L2800DW/\nMFC-L2805DW/MFC-L2820DW)\n25 °C에서 약 480 W\n• (DCP-L2640DW/HL-L2480DW)"
    groups = ck.split_groups(laser)
    assert groups[0][0] == ["HL-L2464DW", "DCP-L2605DW", "MFC-L2800DW", "MFC-L2805DW", "MFC-L2820DW"]
    assert groups[0][1] == "25 °C에서 약 480 W"
    assert groups[1] == (["DCP-L2640DW", "HL-L2480DW"], "")  # 값이 다음 페이지로 넘어간 그룹

    inkjet = "• DCP-T830DW/DCP-T835DW\n복사 3: 약 16W\n대기 4: 약 3.0W"
    assert ck.split_groups(inkjet) == [(["DCP-T830DW", "DCP-T835DW"], "복사 3: 약 16W\n대기 4: 약 3.0W")]
    assert ck.split_groups("약 920 W") == [(None, "약 920 W")]


def test_trailing_paren_models():
    v = "피에조, 70 노즐 x 3 포함 (DCP-T530DW/DCP-T535DW/\nDCP-T536DW)\n피에조, 210 노즐 x 3 포함 (DCP-T730DW/DCP-T830DW)"
    out = ck.trailing_paren_models(v)
    assert out[0] == (["DCP-T530DW", "DCP-T535DW", "DCP-T536DW"], "피에조, 70 노즐 x 3 포함")
    assert out[1][0] == ["DCP-T730DW", "DCP-T830DW"]


def test_footnote_marks_ignores_values():
    assert ck.footnote_marks("인쇄 2") == [2]
    assert ck.footnote_marks("복사 3: 약 16W\n전원 Off 4 5: 약 0.15W") == [3, 4, 5]
    assert ck.footnote_marks("2.7인치(67.5 mm) TFT 컬러 터치스크린 LCD 1") == [1]
    assert ck.footnote_marks("약 920 W") == []
    assert ck.footnote_marks("25 °C에서 약 470 W") == []
    assert ck.footnote_marks("Windows Server 2016 (Windows Server 2019) Windows Server 2022") == []  # 연도


def test_value_footnote_marks_do_not_eat_values():
    # v2: 값 칸의 끝 숫자는 값일 수 있음
    assert ck.footnote_marks("ITU-T 그룹 3", in_label=False) == []
    assert ck.footnote_marks("최대 6", in_label=False) == []
    assert ck.footnote_marks("Windows 10", in_label=False) == []
    assert ck.footnote_marks("복사 3: 약 16W\n전원 Off 4 5: 약 0.15W", in_label=False) == [3, 4, 5]
    assert ck.footnote_marks("4.5cm(1.8인치) TFT 컬러 LCD 1", in_label=False) == [1]


def test_chapter_default_uses_title_keywords():
    # v4.6: 스캔 제목도 HL 포함, ADF 제목은 ADF가 있는 모델만 (DCP-L2605DW·HL-L2464DW 제외, 레이저 p52)
    m = ck.chapter_default(LASER, "Home > 모바일/웹 연결 > AirPrint > AirPrint(macOS)를 사용하여 스캔", None)
    assert m == ck.TARGETS[LASER]
    assert ck.chapter_default(LASER, "Home > 스캔 > ADF에서 양면 스캔", None) == ["DCP-L2640DW", "MFC-L2805DW", "MFC-L2885DW"]
    assert ck.chapter_default(INKJET, "Home > 복사 > ADF로 복사", None) == ["DCP-T730DW", "DCP-T830DW", "DCP-T835DW", "MFC-T930DW"]
    m = ck.chapter_default(LASER, "Home > 문제 해결 > 제품이 네트워크를 통해 인쇄, 스캔 또는 PC-FAX 수신 기능을 사용할 수 없습니다", None)
    assert m == ck.TARGETS[LASER]  # 인쇄도 다루면 전체
    assert ck.chapter_default(LASER, "Home > 모바일/웹 연결 > PC-FAX 수신", None) == ["MFC-L2805DW", "MFC-L2885DW"]


def test_normalize_superscript():
    assert ck.normalize_for_search("표준 80 g/m2 용지") == "표준 80 g/m² 용지"
    assert ck.normalize_for_search("uu 관련 정보: 토너 교체") == "→ 관련 정보: 토너 교체"


# ── v3: 본문 표 ──

def test_join_cell_rejoins_wrapped_korean():
    assert ck.join_cell("토너 카\n트리지를 다시 장착.") == "토너 카트리지를 다시 장착."  # 단어 중간
    assert ck.join_cell("토너 카트리지를 꺼낸\n다음 드럼") == "토너 카트리지를 꺼낸 다음 드럼"  # 단어 경계
    assert ck.join_cell("Brother 고객 서비스\n또는 지역") == "Brother 고객 서비스 또는 지역"
    assert ck.join_cell(None) == ""


def test_render_error_table_rows_with_header_and_carry():
    rows = [
        ["오류 메시지", "원인", "조치"],
        ["[크기 오류 DX]", "드라이버 설정 용지 크기가\n양면에 맞지 않음", "중지/나가기를 누릅니다."],
        ["", "용지함 용지 크기가 맞지 않음", "올바른 용지를 넣습니다."],  # 같은 오류의 두 번째 원인
    ]
    lines, header, last = ck.render_table(rows)
    assert header == ["오류 메시지", "원인", "조치"]
    assert lines[0] == "■ 오류 메시지: [크기 오류 DX] / 원인: 드라이버 설정 용지 크기가 양면에 맞지 않음 / 조치: 중지/나가기를 누릅니다."
    assert lines[1].startswith("■ 오류 메시지: [크기 오류 DX] / 원인: 용지함")  # 앞 칸 물려받음
    # 다음 페이지로 이어진 표: 머리글 없이 시작, 첫 칸이 비어 있음 → 앞 페이지 머리글·행을 물려받음
    lines2, _, _ = ck.render_table([["", "", "잉크가 낮아도 스캔할 수 있습니다."]], header, last)
    assert lines2 == ["■ 오류 메시지: [크기 오류 DX] / 원인: 용지함 용지 크기가 맞지 않음 / 조치: 잉크가 낮아도 스캔할 수 있습니다."]
    # 머리글을 반복하며 이어진 경우도 같음
    lines3, _, _ = ck.render_table([["오류 메시지", "원인", "조치"], ["", "", "잉크가 낮아도 스캔할 수 있습니다."]], header, last)
    assert lines3 == lines2


def test_split_model_blocks():
    lines = [
        ">> DCP-T530DW/DCP-T535DW/DCP-T536DW/DCP-T730DW/DCP-T735DW",
        ">> DCP-T830DW/DCP-T835DW",
        "공통 안내 문장",
        "DCP-T530DW/DCP-T535DW/DCP-T536DW/DCP-T730DW/",
        "DCP-T735DW",
        "1. 플러그를 뽑습니다.",
        "DCP-T830DW/DCP-T835DW",
        "1. 화면에서 [예]를 누릅니다.",
    ]
    blocks, last = ck.split_model_blocks(lines)
    assert blocks[0] == (None, ["공통 안내 문장"])  # >> 링크 줄은 버림
    assert blocks[1][0] == ["DCP-T530DW", "DCP-T535DW", "DCP-T536DW", "DCP-T730DW", "DCP-T735DW"]  # 두 줄 머리
    assert blocks[1][1][1:] == ["1. 플러그를 뽑습니다."]
    assert blocks[2] == (["DCP-T830DW", "DCP-T835DW"], ["DCP-T830DW/DCP-T835DW", "1. 화면에서 [예]를 누릅니다."])
    assert last == ["DCP-T830DW", "DCP-T835DW"]
    # 다음 페이지: 머리 없이 이어지면 앞 블록의 모델
    blocks2, _ = ck.split_model_blocks(["2. 계속합니다."], last)
    assert blocks2 == [(["DCP-T830DW", "DCP-T835DW"], ["2. 계속합니다."])]
    # 모델이 문장 안에 있는 줄은 블록 머리가 아님
    blocks3, _ = ck.split_model_blocks(["(DCP-T830DW/MFC-T930DW) 출력 용지함 커버를 닫습니다."])
    assert blocks3[0][0] is None
    # 괄호 친 모델 줄은 그림 설명·한 문단 조건 → 블록 머리가 아님
    blocks4, _ = ck.split_model_blocks(["(DCP-T530DW/DCP-T730DW)", "9. 공통 단계"])
    assert blocks4 == [(None, ["(DCP-T530DW/DCP-T730DW)", "9. 공통 단계"])]


def test_is_navigation():
    assert ck.is_navigation("• 표기법\n• 상표\n• 저작권 및 라이센스")
    assert ck.is_navigation("관련 정보\n• Brother 제품 청소\n관련 내용:\n• 인쇄 품질 문제")
    assert ck.is_navigation("KOR\n버전 0")
    assert not ck.is_navigation("3. 양손으로 스캐너 커버를 천천히 닫습니다.\n관련 정보\n• 제품 소개")
    assert not ck.is_navigation("• ADF는 다음 페이지를 담을 수 있고 각각 낱장으로 공급합니다.\n최대 50매")


def test_render_table_without_header():
    lines, header, _ = ck.render_table([["경고", "경고는 사망 또는 심각한 부상을 초래할 수 있는 잠재적인 위험이 있는 상황을 나타냅니다."]])
    assert header is None and lines == ["■ 경고 / 경고는 사망 또는 심각한 부상을 초래할 수 있는 잠재적인 위험이 있는 상황을 나타냅니다."]
    assert ck.table_columns([["a", None], [None, None]]) == 1


def test_row_models_from_first_cell_only():
    # v4.3: 표 첫 칸의 괄호 모델 목록만 행 범위. 다른 칸·각주·메뉴 이름 괄호는 아님
    from ingest.chunking import row_models, split_row_models
    assert row_models("■ 다용도 용지함 (DCP-T830DW/ DCP-T835DW/ MFC-T930DW/ MFC-T935DW) (※ 광택지의 경우 …) / 매수: 80") == \
        ["DCP-T830DW", "DCP-T835DW", "MFC-T930DW", "MFC-T935DW"]
    assert row_models("■ 레벨 1: [Tray Setting (용지함설정)] (DCP-T830DW/ DCP-T835DW) / 레벨 2: -") == ["DCP-T830DW", "DCP-T835DW"]
    assert row_models("■ 용지함 / 용지 크기: • DCP-T530DW/ DCP-T535DW A4 / 매수: 150") is None
    assert row_models("■ 용도: 팩스 (※ MFC-T930DW/MFC-T935DW만 해당)") is None
    assert row_models("1. (DCP-T530DW/ DCP-T730DW) 그림 설명") is None
    groups = split_row_models(["■ 용지함 / 매수: 150", "■ 수동 급지 슬롯 (DCP-T530DW/ DCP-T730DW) / 매수: 1",
                               "■ 수동 급지 슬롯 (DCP-T530DW/ DCP-T730DW) / 매수: 1", "각주"])
    assert [g for g, _ in groups] == [None, ["DCP-T530DW", "DCP-T730DW"], None]
    assert len(groups[1][1]) == 2


def test_table_row_labels_in_chunk_file():
    import json
    from pathlib import Path
    p = Path(__file__).resolve().parents[1] / "data" / "chunks" / "chunks.jsonl"
    if not p.exists():
        return
    rows = {c["chunk_id"]: c for c in (json.loads(l) for l in p.open(encoding="utf-8"))}
    multi = [c for c in rows.values() if c["quote_text"].startswith("■ 다용도 용지함 (DCP-T830DW")]
    assert multi and all("DCP-T530DW" not in c["applicable_models"] for c in multi)


def test_leading_paren_models_laser_noise():
    # v4.4: 레이저 사양 '(모델 목록)\n값' 표기
    from ingest.chunking import leading_paren_models
    v = ("(HL-L2464DW/DCP-L2605DW)\nLpAm = 48 dB (A)\n(DCP-L2640DW/HL-L2480DW/DCP-L2680DW/\n"
         "MFC-L2800DW/MFC-L2805DW)\nLpAm = 49 dB (A)")
    g = leading_paren_models(v)
    assert g[0] == (["HL-L2464DW", "DCP-L2605DW"], "LpAm = 48 dB (A)")
    assert "DCP-L2640DW" in g[1][0] and g[1][1] == "LpAm = 49 dB (A)"
    assert leading_paren_models("10Base-T (기본)") == []
    assert leading_paren_models("값 (DCP-L2640DW)") == []


def test_interface_exclusion_requires_one_complete_model_list():
    from scripts.build_chunks import spec_chunks

    model = "DCP-L2640DW"
    group = {"models": [model], "lines": [(1, "100Base-TX")], "pages": {1}}
    row = {"label": "LAN", "sub": "", "crumb": "사양", "subsection": "인터페이스 사양",
           "groups": [group], "pages": {1}, "raw_value": f"({model})\n100Base-TX"}
    def excluded(r):
        return spec_chunks("MAN-LASER-CVL2508", [r], [], [])[0].get("not_applicable_models", [])
    assert "HL-L2464DW" in excluded(row) and model not in excluded(row)
    assert not excluded(dict(row, raw_value=f"({model}/"))
    assert not excluded(dict(row, groups=[group, group]))
    assert not excluded(dict(row, label="메모리"))
