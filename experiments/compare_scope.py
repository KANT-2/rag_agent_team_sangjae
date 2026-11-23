"""같은 로컬 B 엔드포인트에 기존/보완 설정을 번갈아 적용한다. 포털에는 연결하지 않는다."""
import argparse
import hashlib
import json
import logging
import os
import sys
from pathlib import Path
from time import perf_counter

from dotenv import load_dotenv
import psycopg
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
PROBES = {
    "N1": "MFC-L2805DW 소음은 얼마나 나나요?",
    "N2": "MFC-L2805DW 저소음 인쇄 모드의 음압은 몇 dB인가요?",
    "N3": "MFC-L2805DW는 일반 인쇄보다 저소음 모드에서 얼마나 조용해져요?",
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--env", type=Path, required=True)
    parser.add_argument("--index-version", required=True)
    parser.add_argument("--only", nargs="+", help="특정 문항 쌍만 재실행")
    parser.add_argument("--scoped-only", action="store_true", help="저장된 기준선과 비교할 보완 B만 실행")
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    if (out / "responses.jsonl").exists():
        parser.error("새 결과 폴더를 사용하세요.")
    load_dotenv(args.env)
    os.environ.update(PIPELINE_MODE="hybrid", INDEX_VERSION=args.index_version,
                      RUNS_DIR=str(out), RUN_ID="server")
    from app import config, main as server, retrieval
    from app.bm25 import tokenize
    from app.embeddings import MODEL, REVISION
    from eval.run_eval import check_response_format

    corpus = ROOT / "data/chunks/chunks.jsonl"
    chunks = {r["chunk_id"]: r for r in map(json.loads, corpus.read_text(encoding="utf8").splitlines())}
    assert retrieval._bm25().meta["chunks_sha256"] == hashlib.sha256(corpus.read_bytes()).hexdigest()
    with psycopg.connect(os.environ["DATABASE_URL"]) as db:
        rows = db.execute("""SELECT c.chunk_id,c.payload FROM rag.chunks c JOIN rag.embeddings e
            USING (embedding_key) WHERE c.index_version=%s AND e.model_name=%s AND e.model_revision=%s""",
                          (config.INDEX_VERSION, MODEL, REVISION))
        assert dict(rows) == chunks
    tokenize("프린터 용지")
    logging.disable(logging.INFO)
    questions = list(PROBES.items())
    for name in ("holdout", "practice", "dev"):
        path = ROOT / "eval" / (name + "_gold.jsonl")
        questions.extend((r["question_id"], r["question"]) for r in map(json.loads, path.read_text(encoding="utf8").splitlines()))
    with TestClient(server.app) as client, (out / "responses.jsonl").open("x", encoding="utf8") as f:
        for i, (qid, q) in enumerate(questions):
            if args.only and qid not in args.only:
                continue
            for scoped in ((False, True) if i % 2 == 0 else (True, False)):
                if args.scoped_only and not scoped:
                    continue
                config.PIPELINE_CONFIG["scope_completion"] = scoped
                rid = ("scope-" if scoped else "base-") + qid
                start = perf_counter()
                res = client.post("/agent/invoke", json={"question": q, "request_id": rid})
                elapsed = perf_counter() - start
                res.raise_for_status()
                body = res.json()
                log = json.loads((out / "server.jsonl").read_text(encoding="utf8").splitlines()[-1])
                assert log["request_id"] == rid
                row = dict(id=qid, question=q, scoped=scoped, seconds=round(elapsed, 3),
                           status=log["status"], format_errors=check_response_format(body, len(res.content)), response=body)
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
                f.flush()
                print(rid, log["status"], row["seconds"], flush=True)
                if log["status"] not in ("OK", "NO_EVIDENCE"):
                    print(log["error"]["type"], flush=True)


if __name__ == "__main__":
    main()
