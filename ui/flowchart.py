"""Build the submission flowchart from curated states and round metadata only."""
from __future__ import annotations

import json
import re
from pathlib import Path

from ui.data import ROOT, list_rounds

FLOW_DIR = Path("docs/flowchart")
METRICS = ("Answer", "Evidence", "Hit@5", "Abstention", "False Answer")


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
    for r in list_rounds(root, metadata_only=True):
        match = re.fullmatch(r"submission-(\d+)", r["id"].split("/")[-1])
        if not match or int(match[1]) not in merged:
            continue
        submission = merged[int(match[1])]
        for key, value in _metric_fields(r["metrics"]).items():
            if submission.get(key) in (None, ""):
                submission[key] = value
    return sorted(merged.values(), key=lambda s: (_date(s), s.get("time") or "", int(s["id"])))


def render_html(root: Path = ROOT) -> str:
    root = Path(root)
    directory = root / FLOW_DIR
    data = json.loads((directory / "flow_states.json").read_text(encoding="utf-8"))
    data["submissions"] = load_submissions(root)
    payload = json.dumps(data, ensure_ascii=True, allow_nan=False)
    for char in "<>&":
        payload = payload.replace(char, f"\\u{ord(char):04x}")
    template = (directory / "flowchart_template.html").read_text(encoding="utf-8")
    return template.replace("/*__FLOW_DATA__*/", payload)


def write_static(root: Path = ROOT) -> Path:
    directory = Path(root) / FLOW_DIR
    html = render_html(root)
    for name in ("submission-flow.html", "submission-flow-v2.html"):
        (directory / name).write_text(html, encoding="utf-8")
    return directory / "submission-flow.html"


if __name__ == "__main__":
    print(write_static())
