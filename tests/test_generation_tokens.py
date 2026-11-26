"""생성 입력 토큰 줄이기 (하위 질문 정리 · 발췌 압축)."""
from app import generation


def test_clause_parts_drop_model_only_fragments():
    q = "HL-L2464DW, DCP-L2605DW, DCP-L2640DW, MFC-L2805DW, MFC-L2885DW의 LCD 종류와 터치스크린 크기를 모델별로 알려주세요."
    assert generation._clause_parts(q) == ["LCD 종류", "터치스크린 크기를 모델별로 알려주세요."]
    q = "DCP-T530DW/T535DW/T536DW와 DCP-T730DW 이상 모델 간의 컬러 프린트 헤드 노즐 수 차이는 어떻게 되나요?"
    assert len(generation._clause_parts(q)) == 1   # 하위 질문이 하나뿐이면 추가 검색 안 함
    q = "MFC-T930DW/MFC-T935DW의 팩스 사양 중 모뎀 속도, 주소록 저장 개수, 그룹 수"
    assert generation._clause_parts(q) == ["팩스 사양 중 모뎀 속도", "주소록 저장 개수", "그룹 수"]


def test_clause_parts_switch_off_keeps_old_split(monkeypatch):
    monkeypatch.setenv("TOK_CLAUSE_CLEAN", "0")
    q = "HL-L2464DW, DCP-L2605DW의 LCD 종류와 터치스크린 크기"
    assert generation._clause_parts(q)[0] == "HL-L2464DW"


def test_compact_inputs_keeps_only_asked_models_and_drops_repeated_title():
    inputs = {"question": "q", "models": ["HL-L2464DW"], "excerpts": [
        {"ref": 1, "models": ["HL-L2464DW", "DCP-L2605DW"], "title": "A", "text": "A\n본문"},
        {"ref": 2, "models": ["DCP-L2605DW"], "title": "B", "text": "본문"},
        {"ref": 3, "models": ["HL-L2464DW"], "title": None, "text": "본문"}]}
    out = generation._compact_inputs(inputs)
    assert out["excerpts"][0] == {"ref": 1, "models": ["HL-L2464DW"], "text": "A\n본문"}
    assert out["excerpts"][1]["models"] == ["DCP-L2605DW"]   # 질문 모델에 해당 없음 → 원래 목록 유지
    assert "title" not in out["excerpts"][2]
    assert inputs["excerpts"][0]["models"] == ["HL-L2464DW", "DCP-L2605DW"]   # 원본은 그대로


def test_compact_inputs_without_question_models_keeps_lists(monkeypatch):
    inputs = {"question": "q", "models": [], "excerpts": [{"ref": 1, "models": ["A", "B"], "title": "T", "text": "x"}]}
    assert generation._compact_inputs(inputs)["excerpts"][0]["models"] == ["A", "B"]
    monkeypatch.setenv("TOK_COMPACT", "0")
    assert generation._compact_inputs(inputs) is inputs
