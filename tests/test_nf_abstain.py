"""NF 거부 규칙(11/26, TOK_NF_ABSTAIN 기본 켬): '발췌에 없다'로 시작하는 답만 거부로 바꾸고, 이미 답한 문장은 그대로 둔다."""
import pytest

from app.generation import _not_found


@pytest.mark.parametrize("answer", [
    "제공된 설명서에는 MFC-T930DW의 페이지당 팩스 전송 시간이 나와 있지 않습니다.",
    "발췌문에는 전원 코드 길이가 명시되어 있지 않습니다.",
    "설명서에서 해당 수치를 확인할 수 없습니다.",
    "다만 제공된 발췌문에는 해당 모델의 예열 시간이 나와 있지 않습니다.",  # r2: 대조 표현이 앞에만 있으면 거부
])
def test_not_found_sentences_become_refusal(answer):
    assert _not_found(answer)


@pytest.mark.parametrize("answer", [
    "허용 범위는 2~4단계이고, 기본값은 명시돼 있지 않습니다.",  # 앞에서 이미 답함
    "명시는 없지만 표의 값이 105~215.9 mm이므로 A4는 넣을 수 있습니다.",  # 추론해서 답함
    "스캐너 유리에 올릴 수 있는 원고의 최대 길이는 297mm입니다.",
    "동보 전송 그룹은 최대 6개까지 저장할 수 있습니다.",
])
def test_real_answers_stay(answer):
    assert not _not_found(answer)
