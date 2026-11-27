"""정확도 우선 모드(HEAVY): 기본은 꺼짐, 켜도 대상 10종 안에서만 동작한다."""
import re

from app import heavy


def test_heavy_off_by_default(monkeypatch):
    monkeypatch.delenv("HEAVY", raising=False)
    assert not heavy.enabled()
    assert heavy.drafts() >= 1


def test_targets_are_the_ten_models():
    assert len(heavy.TARGETS) == 10 and "MFC-L2920DW" not in heavy.TARGETS


def test_ref_markers_removed_but_buttons_kept():
    pat = r"(?:\s*\[\d{1,2}\])+(?=\s|$|[.,])"
    assert re.sub(pat, "", "있어야 합니다. [2] [1]") == "있어야 합니다."
    assert re.sub(pat, "", "[고품질]만 [OK]를") == "[고품질]만 [OK]를"
