"""Metadata-only flowchart regression tests; no network or database."""
import json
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
    assert len(original) == 10
    assert flowchart.load_submissions(ROOT) == original
    assert [(s["id"], s["commit"], s["score"]) for s in original if s["id"] == 79] == [(79, "9378c74", 89.02)]


def test_unregistered_round_is_ignored(workspace, monkeypatch):
    original = flowchart.load_submissions(workspace)
    round_file(workspace)
    monkeypatch.setattr(data, "_official_logs", lambda *_: pytest.fail("read response logs"))
    submissions = flowchart.load_submissions(workspace)
    assert len(submissions) == 10
    assert submissions == original
    html = flowchart.render_html(workspace)
    assert "FINAL" not in html and "점수 반영 안 됨" not in html
    assert "/*__FLOW_DATA__*/" not in html
    assert "d*2+j" not in html and "selectSubmission(submissions.length-1)" in html


def test_priority_missing_zero_false_and_safe_json(workspace, monkeypatch):
    path = workspace / flowchart.FLOW_DIR / "flow_states.json"
    doc = json.loads(path.read_text(encoding="utf-8"))
    s = doc["submissions"][-1]
    s.update(score=0, tokens=None, representative=False, owner="</script><img src=x onerror=alert(1)>")
    path.write_text(json.dumps(doc), encoding="utf-8")
    round_file(workspace, 86, metrics={"Composite": 99, "tokens": 123})
    monkeypatch.setattr(data, "_official_logs", lambda *_: pytest.fail("read response logs"))
    result = flowchart.load_submissions(workspace)[-1]
    assert result["score"] == 0 and result["tokens"] == 123 and result["representative"] is False
    assert result["commit"] == "bd2be69"
    html = flowchart.render_html(workspace)
    assert "</script><img" not in html and r"\u003c/script\u003e" in html
    assert "esc(s.owner)" in html and "esc(s.commit)" in html


def test_static_outputs(workspace):
    path = flowchart.write_static(workspace)
    assert path.read_bytes() == path.with_name("submission-flow-v2.html").read_bytes()

