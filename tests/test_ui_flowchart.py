"""Metadata-only flowchart regression tests; no network or database."""
import json
import re
import shutil
from pathlib import Path

import pytest

from ui import data, flowchart

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def workspace(tmp_path):
    directory = tmp_path / flowchart.FLOW_DIR
    directory.mkdir(parents=True)
    for name in ("flow_states.json", "flowchart_template.html"):
        shutil.copyfile(ROOT / flowchart.FLOW_DIR / name, directory / name)
    return tmp_path


def round_file(root, number=99, **overrides):
    directory = root / f"experiments/2026-11-30/submission-{number}"
    directory.mkdir(parents=True, exist_ok=True)
    record = dict(date="2026-11-30 12:30", commit="abcdef0", index_version="unknown-v6",
                  metrics={"Composite": 0, "tokens": 0, "Answer": 0})
    record.update(overrides)
    (directory / "round.json").write_text(json.dumps(record), encoding="utf-8")


def test_preserve_all_curated_fields():
    original = json.loads((ROOT / flowchart.FLOW_DIR / "flow_states.json").read_text(encoding="utf-8"))["submissions"]
    assert len(original) == 11
    assert flowchart.load_submissions(ROOT) == original
    assert [(s["id"], s["commit"], s["score"]) for s in original if s["id"] == 79] == [(79, "9378c74", 89.02)]


def test_unregistered_round_is_ignored(workspace, monkeypatch):
    original = flowchart.load_submissions(workspace)
    round_file(workspace)
    monkeypatch.setattr(data, "_official_logs", lambda *_: pytest.fail("read response logs"))
    submissions = flowchart.load_submissions(workspace)
    assert len(submissions) == 11
    assert submissions == original
    html = flowchart.render_html(workspace)
    assert "FINAL" in html and "95.49" in html
    assert "점수 반영 없음" in html
    assert 99 not in [s["id"] for s in submissions]
    assert "/*__FLOW_DATA__*/" not in html
    assert "d*2+j" not in html and "selectSubmission(submissions.length-1)" in html


def test_priority_missing_zero_false_and_safe_json(workspace, monkeypatch):
    path = workspace / flowchart.FLOW_DIR / "flow_states.json"
    doc = json.loads(path.read_text(encoding="utf-8"))
    s = next(s for s in doc["submissions"] if s["id"] == 86)
    s.update(score=0, tokens=None, representative=False, owner="</script><img src=x onerror=alert(1)>")
    path.write_text(json.dumps(doc), encoding="utf-8")
    round_file(workspace, 86, metrics={"Composite": 99, "tokens": 123})
    monkeypatch.setattr(data, "_official_logs", lambda *_: pytest.fail("read response logs"))
    result = next(s for s in flowchart.load_submissions(workspace) if s["id"] == 86)
    assert result["score"] == 0 and result["tokens"] == 123 and result["representative"] is False
    assert result["commit"] == "bd2be69"
    html = flowchart.render_html(workspace)
    assert "</script><img" not in html and r"\u003c/script\u003e" in html
    assert "esc(s.owner)" in html and "esc(s.commit)" in html


def test_static_outputs(workspace):
    path = flowchart.write_static(workspace)
    assert path.read_bytes() == path.with_name("submission-flow-v2.html").read_bytes()


def test_embedded_flowchart_resizes_safely(workspace):
    path = flowchart.write_static(workspace)
    html = path.read_text(encoding="utf-8")
    assert re.search(r"try\s*\{\s*const frame=window\.frameElement;\s*if\(frame\)", html)
    assert "document.documentElement.scrollHeight" in html
    assert "frame.style.height=height+'px'" in html
    assert "catch (_)" in html
    assert "new ResizeObserver(scheduleFrameResize)" in html
    assert "addEventListener('load',scheduleFrameResize)" in html
    assert "addEventListener('resize',scheduleFrameResize)" in html


def test_flowchart_page_layout_is_local():
    source = (ROOT / "ui/views/flowchart.py").read_text(encoding="utf-8")
    assert "height=3400, scrolling=False" in source
    assert "scrolling=True" not in source
    assert source.index("theme.apply(") < source.index("st.markdown(")
    assert "max-width: min(1680px, 100%)" in source
    assert ".block-container iframe { width: 100%; }" in source
    assert "max-width:1240px" in (ROOT / "ui/theme.py").read_text(encoding="utf-8")


def test_final_curated_submission(workspace):
    final = flowchart.load_submissions(workspace)[-1]
    assert (final["id"], final["commit"], final["date"], final["time"]) == (93, "04e4ef2", "11/30", "12:41")
    assert final["score"] == 95.49 and final["p95"] == "20.859s"
    assert final["metrics"] == "95.56 / 96.15 / 96.15 / 96.67 / 0"
    assert final["tokens"] == 2055227 and final["index"] == "v55b"
    assert final["status"] == "확정 · 종합 1위"
    assert final["state"] == dict(review=False, noSpec=True, diet=True, heavy=True, hvp=True, pad=True, link=False, top=9)
    assert final["owner"] == "우섭 · 상재"


def test_final_score_can_be_filled_in_json(workspace):
    path = workspace / flowchart.FLOW_DIR / "flow_states.json"
    doc = json.loads(path.read_text(encoding="utf-8"))
    doc["submissions"][-1].update(score=90.5, metrics="90 / 91 / 92 / 93 / 0")
    path.write_text(json.dumps(doc), encoding="utf-8")
    final = flowchart.load_submissions(workspace)[-1]
    assert final["score"] == 90.5 and final["metrics"] == "90 / 91 / 92 / 93 / 0"



def test_generated_html_is_dark_only(workspace):
    html = flowchart.render_html(workspace)
    assert "prefers-color-scheme" not in html
    assert "data-theme" not in html
    root = re.search(r":root\s*\{([^}]+)\}", html)
    assert root is not None
    assert re.search(r"(?:^|;)\s*color-scheme\s*:\s*dark\s*(?:;|$)", root[1])
    assert "--night:#0d0b1a" in root[1]
    assert "background:var(--night)" in html
