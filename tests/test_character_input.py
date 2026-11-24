import pytest

from app.retrieval import _asks_character_input, _character_source


@pytest.mark.parametrize("question,expected", [
    ("와이파이 비번에 골뱅이가 있는데 어떻게 쳐요?", True),
    ("제어판에서 !를 찍으려면 어떤 키를 누르나요?", True),
    ("터치 화면에서 대문자로 전환하려면?", True),
    ("공유기 비밀번호를 어떻게 입력하고 연결하나요?", False),
    ("특수문자가 포함된 비밀번호를 입력해도 연결에 실패해요", False),
    ("와이파이에 느낌표가 떠요. 어떤 버튼을 누르나요?", False),
])
def test_character_input_intent(question, expected):
    assert _asks_character_input(question) is expected


def test_respect_model_specific_instruction_inside_shared_guide():
    guide = dict(chunk_id="guide", document_type="quick_setup_guide", title="무선 설정",
                 applicable_models=["DCP-test", "MFC-test"],
                 text="LCD DCP 모델의 경우: ▲ 또는 ▼를 길게 눌러 다음 문자 중 하나를 선택합니다.")
    manual = dict(chunk_id="manual", title="제품에서 텍스트를 입력하는 방법",
                  applicable_models=["MFC-test"], text="터치 화면에서 문자 전환을 누릅니다.")
    rows = {c["chunk_id"]: c for c in (guide, manual)}
    hits = [{"chunk_id": i} for i in rows]
    assert _character_source(hits, rows, "MFC-test") is manual
    assert _character_source(hits, rows, "DCP-test") is guide
    assert _character_source(hits, rows, "HL-test") is None
