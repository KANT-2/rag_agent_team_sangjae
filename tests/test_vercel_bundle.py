"""Vercel 배포 묶음 (scripts/vercel_bundle.py): python -m pytest -q"""
import json
import re
from pathlib import Path

from scripts import vercel_bundle as vb

ROOT = Path(__file__).resolve().parent.parent


def pins(path: Path) -> dict[str, str]:
    out = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^\s*([A-Za-z0-9_.\-]+)(?:\[[^\]]+\])?==([^\s#]+)", line)
        if m:
            out[m.group(1).lower().replace("_", "-")] = m.group(2)
    return out


def test_server_requirements_match_repo_pins():
    """Vercel용 목록은 저장소 requirements.txt의 부분집합이고 버전이 같아야 한다 (로컬과 같은 동작)."""
    server, repo = pins(vb.TEMPLATE / "requirements.txt"), pins(ROOT / "requirements.txt")
    assert server and all(repo.get(name) == ver for name, ver in server.items()), (server, repo)
    assert "streamlit" not in server and "pdfplumber" not in server


def test_bundle_has_app_index_and_no_secrets(tmp_path):
    bm25 = tmp_path / "bm25.pkl"
    bm25.write_bytes(b"fake")
    bm25.with_suffix(".meta.json").write_text(json.dumps({"n_chunks": 3}), encoding="utf-8")
    out = tmp_path / "bundle"
    (out / ".vercel").mkdir(parents=True)
    (out / ".vercel" / "project.json").write_text("{}", encoding="utf-8")
    info = vb.build(out, "HEAD", bm25)
    assert info["bm25"] == {"n_chunks": 3} and len(info["commit"]) == 40
    assert (out / "app" / "main.py").exists() and (out / "index" / "bm25.pkl").read_bytes() == b"fake"
    assert all((out / name).exists() for name in vb.TEMPLATE_FILES)
    assert (out / ".vercel" / "project.json").exists()  # vercel link 정보 보존
    assert not any(p.name.startswith(".env") for p in out.rglob("*") if p.name != ".vercelignore")
    assert json.loads((out / "vercel.json").read_text(encoding="utf-8"))["functions"]["index.py"]["maxDuration"] <= 60
