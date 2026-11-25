"""v4.9 방향 버튼 복원 단위 테스트 (PDF 없이 도형·글자 사전으로)."""
from ingest.icons import fix_symbol_chars
from ingest.qsg import _buttons, _triangle_dir


def tri(pts):
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return {"pts": pts, "x0": min(xs), "x1": max(xs), "top": min(ys), "bottom": max(ys),
            "width": max(xs) - min(xs), "height": max(ys) - min(ys),
            "fill": True, "non_stroking_color": (0.0, 0.0, 0.0, 1.0)}


# 잉크젯 가이드 3쪽 실제 꼭짓점 (변 중간점 포함, ▲도 세로가 더 김)
LEFT = tri([(407.2, 219.5), (405.0, 217.9), (407.2, 216.4), (409.4, 214.8), (409.4, 221.1), (407.2, 219.5)])
RIGHT = tri([(437.6, 232.7), (435.4, 234.3), (435.4, 228.0), (437.6, 229.6), (439.8, 231.1), (437.6, 232.7)])
UP = tri([(403.8, 176.8), (401.5, 176.8), (402.7, 173.7), (403.8, 170.7), (404.9, 173.7), (406.1, 176.8), (403.8, 176.8)])
DOWN = tri([(457.7, 122.9), (456.5, 126.0), (455.4, 122.9), (454.3, 119.9), (458.8, 119.9), (457.7, 122.9)])


def test_triangle_direction_from_real_points():
    assert [_triangle_dir(t) for t in (LEFT, RIGHT, UP, DOWN)] == ["◀", "▶", "▲", "▼"]


def test_not_a_triangle():
    octagon = tri([(134.9, 249.2), (134.9, 251.8), (133.5, 253.2), (130.8, 253.2), (129.4, 251.8),
                   (129.4, 249.2), (130.8, 247.8), (133.5, 247.8)])
    assert _triangle_dir(octagon) is None


class FakePage:
    def __init__(self, curves=(), chars=()):
        self.curves = list(curves)
        self.chars = list(chars)


def word(text, x0, top=214.0):
    return {"text": text, "x0": x0, "x1": x0 + 10, "top": top, "bottom": top + 9, "size": 9.0}


def test_button_needs_particle_or_tto_neun_right_after():
    page = FakePage([LEFT])
    assert [b["text"] for b in _buttons(page, [word("을", 409.7)])] == ["◀"]
    assert [b["text"] for b in _buttons(page, [word("또는", 409.7)])] == ["◀"]
    assert _buttons(page, [word("누릅니다", 409.7)]) == []      # 조사가 아니면 장식 도형
    assert _buttons(page, [word("을", 430.0)]) == []            # 4pt보다 멀면 다른 그림


def test_symbol_font_letters_to_buttons():
    chars = [{"text": t, "fontname": f} for t, f in
             [("a", "X+BSymbolFont"), ("b", "X+BSymbolFont"), ("c", "X+BSymbolFont"), ("d", "X+BSymbolFont"),
              ("u", "X+BSymbolFont"), ("c", "X+Arial")]]
    page = FakePage(chars=chars)
    assert fix_symbol_chars(page) == 4
    assert "".join(c["text"] for c in chars) == "▲▼▶◀uc"   # u(관련 정보 표시)·일반 글꼴 c는 그대로
    assert fix_symbol_chars(page) == 0                       # 두 번 불러도 같음


def test_qsg_icon_signatures_are_guide_only():
    """가이드 전용 아이콘 사전은 설명서용 icons.json과 따로 둔다 (같은 모양이 다른 뜻일 수 있음)."""
    from ingest.icons import icon_names
    from ingest.qsg import QSG_ICONS
    assert set(QSG_ICONS.values()) == {"7", "8", "홈", "Wi-Fi"}  # Wi-Fi: 잉크젯 가이드 7쪽 (v4.13.3)
    assert not set(QSG_ICONS) & set(icon_names())
