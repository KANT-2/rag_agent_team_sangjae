"""Metadata-only flowchart regression tests; no network or database."""
import json
import shutil
import subprocess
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


def test_new_final_fallback_and_secrets(workspace, monkeypatch):
    def no_git(*args, **kwargs):
        raise FileNotFoundError("git unavailable")
    monkeypatch.setattr(subprocess, "run", no_git)
    round_file(workspace)
    env = workspace / flowchart.ENV_PATH
    env.parent.mkdir(parents=True)
    env.write_text("TOK_NO_SPEC=1\nTOK_RULE_REFUSE=1\nHEAVY=1\nTOK_SCOPE_MODE=pad\n"
                   "TOK_LINK_FOLLOW=3\nTOK_TOP=invalid\nTOK_API_KEY=secret-canary\n"
                   "TOK_SECRET=secret-canary\nTOKEN=secret-canary\nSUPABASE_URL=secret-canary\n",
                   encoding="utf-8")
    submissions = flowchart.load_submissions(workspace)
    assert len(submissions) == 11
    final = submissions[-1]
    assert final["id"] == 99 and final["date"] == "2026-11-30"
    assert final["owner"] == "자동 추가" and final["index"] == "v6"
    assert final["index_full"] == "unknown-v6"
    assert final["score"] == 0 and final["tokens"] == 0
    assert final["state"] == dict(noSpec=True, review=False, diet=True, heavy=True, pad=True, link=True, top=None)
    assert final["changes"] == ["색인 v55b → v6"]
    html = flowchart.render_html(workspace)
    assert "secret-canary" not in html
    assert "FINAL / WORLD F" in html and "점수 반영 안 됨" in html
    assert "/*__FLOW_DATA__*/" not in html
    assert "d*2+j" not in html and "selectSubmission(submissions.length-1)" in html


def test_git_diff_limits_and_allowlist(workspace, monkeypatch):
    round_file(workspace)
    def git(args, **kwargs):
        text = "TOK_TOP=9\nTOK_DELETE=1\nHEAVY=0\n"
        if args[2].startswith("abcdef0:"):
            text = "TOK_TOP=11\nHEAVY=1\n" + "\n".join(f"TOK_ADD{i}=1" for i in range(8))
        return subprocess.CompletedProcess(args, 0, stdout=text + "\nTOK_PASSWORD=secret-canary")
    monkeypatch.setattr(subprocess, "run", git)
    final = flowchart.load_submissions(workspace)[-1]
    assert final["state"]["top"] == 11
    assert len(final["changes"]) == 7
    assert "HEAVY: 0 → 1" in final["changes"]
    assert "secret-canary" not in json.dumps(final)
    round_file(workspace, commit="1234567")
    assert flowchart.load_submissions(workspace)[-1]["state"]["top"] == 9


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


def test_metadata_only_and_numeric_sort(workspace, monkeypatch):
    monkeypatch.setattr(data, "_official_logs", lambda *_: pytest.fail("read response logs"))
    monkeypatch.setattr(flowchart, "_env", lambda *_: {})
    round_file(workspace, 101)
    round_file(workspace, 99)
    (workspace / "experiments/2026-11-30/submission-200").mkdir()
    assert [s["id"] for s in flowchart.load_submissions(workspace)][-2:] == [99, 101]


def test_static_outputs(workspace):
    path = flowchart.write_static(workspace)
    assert path.read_bytes() == path.with_name("submission-flow-v2.html").read_bytes()


@pytest.mark.parametrize("full, short", [
    ("v55b-openai-1024", "v55b"),
    ("eval-v5.4-openai-1024", "v5.4"),
    ("v5.2-openai-1024", "v5.2"),
    ("unregistered", "unregistered"),
])
def test_auto_index_normalization(workspace, monkeypatch, full, short):
    round_file(workspace, commit="bd2be69", index_version=full)
    monkeypatch.setattr(flowchart, "_env", lambda *_: {})
    submissions = flowchart.load_submissions(workspace)
    previous, final = submissions[-2:]
    assert previous["id"] == 86 and previous["index"] == "v55b"
    assert final["index"] == short and final["index_full"] == full
    assert final["changes"] == ([] if short == "v55b" else [f"색인 v55b → {short}"])
    html = flowchart.render_html(workspace)
    assert "전체 색인: '+esc(s.index_full)" in html
    assert "전체 색인: '+s.index_full" in html  # Escaped by tipHTML's list renderer.
    assert "Object.hasOwn(indexHistory,s.index)?indexHistory[s.index]:s.index" in html
    doc = json.loads((workspace / flowchart.FLOW_DIR / "flow_states.json").read_text(encoding="utf-8"))
    if short == "v55b":
        assert "1,761" in doc["indexHistory"][final["index"]]


def test_env_index_alias_is_not_a_change(workspace, monkeypatch):
    round_file(workspace, index_version="v55b-openai-1024")
    monkeypatch.setattr(flowchart, "_env", lambda root, commit: {
        "INDEX_VERSION": "v55b-openai-1024" if commit == "abcdef0" else "v55b",
    })
    assert flowchart.load_submissions(workspace)[-1]["changes"] == []


def test_full_index_is_script_safe(workspace, monkeypatch):
    round_file(workspace, index_version="v55b-</script><img src=x onerror=alert(1)>")
    monkeypatch.setattr(flowchart, "_env", lambda *_: {})
    html = flowchart.render_html(workspace)
    assert "</script><img" not in html
    assert r"\u003c/script\u003e" in html
