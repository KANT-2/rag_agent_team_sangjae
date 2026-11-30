"""Build the submission flowchart from curated states and round metadata only."""
from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

from ui.data import ROOT, _chunks_label, list_rounds

FLOW_DIR = Path("docs/flowchart")
ENV_PATH = "deploy/vercel/vercel.env"
METRICS = ("Answer", "Evidence", "Hit@5", "Abstention", "False Answer")


def _env(root: Path, commit: str) -> dict[str, str]:
    text = None
    if re.fullmatch(r"[0-9a-fA-F]{7,40}", commit or ""):
        try:
            text = subprocess.run(
                ["git", "show", f"{commit}:{ENV_PATH}"], cwd=root,
                capture_output=True, text=True, encoding="utf-8", errors="replace",
                check=True, timeout=10,
            ).stdout
        except (OSError, subprocess.SubprocessError):
            pass
    if text is None:
        try:
            text = (root / ENV_PATH).read_text(encoding="utf-8")
        except OSError:
            text = ""
    result = {}
    for line in text.splitlines():
        key, sep, _ = line.strip().partition("=")
        key = key.strip()
        # Reject secret names before parsing any value. Never persist raw env.
        if not sep or any(x in key.upper() for x in
                          ("KEY", "SECRET", "PASSWORD", "TOKEN", "DATABASE_URL", "SUPABASE")):
            continue
        if not re.fullmatch(r"(?:TOK_[A-Z0-9_]+|HEAVY[A-Z0-9_]*|INDEX_VERSION|PIPELINE_MODE|RUN_LOG_DB)", key):
            continue
        value = line.split("=", 1)[1].strip()
        result[key] = value.split(" #", 1)[0].strip().strip("\"'")
    return result


def _state(env: dict) -> dict:
    try:
        top = int(env.get("TOK_TOP", ""))
    except ValueError:
        top = None
    no_spec = env.get("TOK_NO_SPEC") == "1"
    return dict(noSpec=no_spec, review=not no_spec,
                diet=env.get("TOK_RULE_REFUSE") == "1", heavy=env.get("HEAVY") == "1",
                pad=env.get("TOK_SCOPE_MODE") == "pad",
                link=env.get("TOK_LINK_FOLLOW", "0") not in ("", "0"), top=top)


def _date(s: dict) -> str:
    date = s["date"].split()[0].split("T")[0]
    return "2026-" + date.replace("/", "-") if "/" in date else date


def _metric_fields(metrics: dict) -> dict:
    p95 = metrics.get("P95_ms")
    return dict(score=metrics.get("Composite"), tokens=metrics.get("tokens"),
                metrics=" / ".join(str(metrics[k]) if metrics.get(k) is not None else "—" for k in METRICS),
                p95=f"{p95 / 1000:g}s" if p95 is not None else None)


def load_submissions(root: Path = ROOT) -> list[dict]:
    root = Path(root)
    known = json.loads((root / FLOW_DIR / "flow_states.json").read_text(encoding="utf-8"))
    merged = {int(s["id"]): s for s in known["submissions"]}
    added = set()
    for r in list_rounds(root, metadata_only=True):
        match = re.fullmatch(r"submission-(\d+)", r["id"].split("/")[-1])
        if not match:
            continue
        number = int(match[1])
        fields = _metric_fields(r["metrics"])
        if number in merged:
            for key, value in fields.items():
                if merged[number].get(key) in (None, ""):
                    merged[number][key] = value
            continue
        date, _, time = r["date"].replace("T", " ").partition(" ")
        merged[number] = dict(id=number, date=date, time=time, commit=r["commit"],
                              index=_chunks_label(r["index_version"]) if r["index_version"] else "—",
                              index_full=r["index_version"] or "", owner="자동 추가",
                              representative=False, changes=[], **fields)
        added.add(number)
    submissions = sorted(merged.values(), key=lambda s: (_date(s), s.get("time") or "", int(s["id"])))
    envs = {}
    def config(s):
        commit = s.get("commit", "")
        if commit not in envs:
            envs[commit] = _env(root, commit)
            if "INDEX_VERSION" in envs[commit]:
                envs[commit]["INDEX_VERSION"] = _chunks_label(envs[commit]["INDEX_VERSION"])
        return envs[commit]
    for i, s in enumerate(submissions):
        if s["id"] not in added:
            continue
        env = config(s)
        s["state"] = _state(env)
        previous = submissions[i - 1] if i else None
        old = config(previous) if previous else {}
        keys = sorted(k for k in env.keys() | old.keys()
                      if k.startswith(("TOK_", "HEAVY")) or k == "INDEX_VERSION")
        s["changes"] = [f"{k}: {old.get(k, '(없음)')} → {env.get(k, '(없음)')}"
                        for k in keys if old.get(k) != env.get(k)][:6]
        if previous and previous["index"] != s["index"]:
            s["changes"].append(f"색인 {previous['index']} → {s['index']}")
    return submissions


def render_html(root: Path = ROOT) -> str:
    root = Path(root)
    directory = root / FLOW_DIR
    data = json.loads((directory / "flow_states.json").read_text(encoding="utf-8"))
    data["submissions"] = load_submissions(root)
    payload = json.dumps(data, ensure_ascii=True, allow_nan=False)
    for char in "<>&":
        payload = payload.replace(char, f"\\u{ord(char):04x}")
    template = (directory / "flowchart_template.html").read_text(encoding="utf-8")
    # Keep full metadata names in tooltips only; all lookups use the short index.
    template = template.replace(
        "indexExtra[s.index]?[indexExtra[s.index]]:[],indexMeta",
        "[...(indexExtra[s.index]?[indexExtra[s.index]]:[]),"
        "...(s.index_full?['전체 색인: '+s.index_full]:[])],indexMeta",
    ).replace(
        "담당: '+esc(s.owner)+'</div><div class=\"tip-row\">색인 ",
        "담당: '+esc(s.owner)+'</div>'+"
        "(s.index_full?'<div class=\"tip-row\">전체 색인: '+esc(s.index_full)+'</div>':'')+"
        "'<div class=\"tip-row\">색인 ",
    )
    return template.replace("/*__FLOW_DATA__*/", payload)


def write_static(root: Path = ROOT) -> Path:
    directory = Path(root) / FLOW_DIR
    html = render_html(root)
    for name in ("submission-flow.html", "submission-flow-v2.html"):
        (directory / name).write_text(html, encoding="utf-8")
    return directory / "submission-flow.html"


if __name__ == "__main__":
    print(write_static())
