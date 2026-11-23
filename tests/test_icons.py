"""버튼 아이콘 이름 복원 (ingest/icons.py, v4.7)."""
from ingest.icons import annotate_lines, icon_names, signature


def test_signature_is_order_independent_and_dictionary_has_home():
    a = [("rect", {"x0": 0, "x1": 20, "top": 0, "bottom": 18}), ("curve", {"x0": 3, "x1": 16, "top": 2, "bottom": 16, "pts": [0] * 14})]
    assert signature(a) == signature(list(reversed(a))) == "cur:13x14:14|rect:20x18"
    assert icon_names()["cur:13x14:14|rect:20x18"] == "홈"


def test_annotate_inserts_name_before_the_right_particle():
    ch = {"text": "를", "x0": 88.5, "top": 713.6}
    line = {"text": "2. 를 누릅니다. 다시 를 누릅니다.",
            "chars": [{"text": "2", "x0": 52, "top": 714}, {"text": "를", "x0": 88.5, "top": 713.6},
                      {"text": "를", "x0": 150.0, "top": 713.6}]}
    assert annotate_lines([line], [(ch, "홈")]) == ["2. [홈]를 누릅니다. 다시 를 누릅니다."]
