from app.retrieval import _package_source


def test_package_contents_requires_matching_item_and_packing_intent():
    class Inventory:
        def execute(self, sql, params):
            assert params[1] == "printer"
            return [({"quote_text": "제품 구성품 안내"},), ({"quote_text": "USB 케이블은 별도로 구입합니다."},)]

    db = Inventory()
    assert _package_source(db, "USB 케이블도 상자에 들어 있나요?", "printer")["quote_text"].startswith("USB")
    assert _package_source(db, "상자에 헤드셋도 있나요?", "printer") is None
    for question in ("동봉된 USB 케이블을 어디에 연결하나요?", "박스에 든 토너로 몇 장 뽑나요?",
                     "상자에 있던 토너를 어떻게 교체해요?", "USB 케이블은 어느 단자에 꽂나요?"):
        assert _package_source(None, question, "printer") is None
