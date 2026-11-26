"""DB_SCHEMA.run_log에서 시간 범위의 요청 기록을 꺼내 JSONL(원문 전체)과 읽기용 Markdown으로 저장한다.

공식 제출 응답 보관용 (서버 RUN_LOG_DB=1). 시각은 KST로 받는다. 우리 확인 요청은 --official로 뺀다.

사용 (저장소 루트, DATABASE_URL·DB_SCHEMA를 넣은 창에서):
  .venv\\Scripts\\python -m scripts.export_run_log --since "2026-11-26 09:00" --until "2026-11-26 10:30" --official --out experiments/2026-11-26/submission-1
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

import psycopg
from dotenv import load_dotenv

from app import config

# 우리 쪽 확인 요청 ID 접두어 (공식 Runner 요청이 아님)
OURS = ("p3prod-", "replay", "cold-", "warm-", "chk", "v6", "v8", "ui-", "preflight-check")


def fetch(conn, since: str, until: str) -> list[dict]:
    rows = conn.execute(config.sql("""SELECT created_at AT TIME ZONE 'Asia/Seoul', record, stages FROM rag.run_log
        WHERE created_at >= (%s::timestamp AT TIME ZONE 'Asia/Seoul') AND created_at < (%s::timestamp AT TIME ZONE 'Asia/Seoul')
        ORDER BY created_at, id"""), (since, until)).fetchall()
    return [{"received_kst": ts.isoformat(sep=" ", timespec="seconds"), **rec, "stages": stages} for ts, rec, stages in rows]


def markdown(rows: list[dict]) -> str:
    out = ["| # | 수신(KST) | 요청 ID | 질문 | 거부 | 인용 | 토큰 | 지연 | 답변 |", "|---|---|---|---|---|---|---|---|---|"]
    cell = lambda s: str(s or "").replace("|", "\\|").replace("\n", " ")
    for i, r in enumerate(rows, 1):
        resp = r.get("response") or {}
        cites = ", ".join(f"{e.get('document_id', '').split('-')[1] if '-' in str(e.get('document_id')) else e.get('document_id')} "
                          f"{e.get('pdf_page')}" for e in resp.get("evidence") or [])
        out.append(f"| {i} | {r['received_kst'][11:]} | {cell(r.get('request_id'))} | {cell(r.get('question'))} | "
                   f"{'예' if resp.get('abstained') else ''} | {cell(cites)} | {(resp.get('usage') or {}).get('total_tokens', '')} | "
                   f"{round(((r.get('latency_ms') or {}).get('total') or 0) / 1000, 1)}초 | {cell(resp.get('answer'))} |")
    return "\n".join(out) + "\n"


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--since", required=True, help='KST 시작, 예: "2026-11-26 09:00"')
    p.add_argument("--until", required=True, help='KST 끝(미포함)')
    p.add_argument("--official", action="store_true", help="우리 확인 요청(p3prod-·replay·cold- 등)을 뺀다")
    p.add_argument("--out", type=Path, required=True, help="저장 폴더 (run-log.jsonl, run-log.md)")
    a = p.parse_args()
    load_dotenv()
    with psycopg.connect(os.environ["DATABASE_URL"], connect_timeout=10) as conn:
        rows = fetch(conn, a.since, a.until)
    if a.official:
        rows = [r for r in rows if not str(r.get("request_id") or "").startswith(OURS)]
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "run-log.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    (a.out / "run-log.md").write_text(markdown(rows), encoding="utf-8")
    qs = {r.get("question") for r in rows}
    print(f"{len(rows)}건 (질문 {len(qs)}개) → {a.out / 'run-log.jsonl'}, {a.out / 'run-log.md'}")


if __name__ == "__main__":
    main()
