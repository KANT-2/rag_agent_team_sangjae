import pytest

from app.retrieval import _package_source


@pytest.mark.parametrize("question", [
    "파일 수에 하위 폴더도 포함되나요?",
    "응용 프로그램 포함 설치에 필요한 공간은?",
    "문자 목록에 공백이 들어 있나요?",
])
def test_nonphysical_inclusion_does_not_query_package_list(question):
    assert _package_source(None, question, "DCP-L2605DW") is None


def test_cable_inclusion_without_box_keyword(monkeypatch):
    row = {"quote_text": "USB 케이블을 별도로 준비하십시오."}

    class PackageList:
        def execute(self, *_):
            return [(row,)]

    monkeypatch.setattr("app.retrieval.tokenize", lambda _: ["케이블"])
    assert _package_source(PackageList(), "USB 케이블도 포함되나요?", "DCP-L2605DW") == row
