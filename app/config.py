"""서버 설정. 값은 환경 변수(.env)로 바꿀 수 있다."""
import os
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()
# Vercel Git 배포: 비밀이 아닌 설정 기본값(스키마·색인 버전 등). 프로젝트 환경변수가 있으면 그쪽이 우선이다.
if os.getenv("VERCEL"):
    load_dotenv(Path(__file__).resolve().parents[1] / "deploy" / "vercel" / "vercel.env")

# Runner는 60초가 지나면 시간 초과로 처리한다.
# 그 전에 끊고 거부 응답을 보내도록 내부 마감을 둔다 (docs/interfaces.md 3절, PR #32 논의).
DEADLINE_S = float(os.getenv("DEADLINE_S", "50"))

# 공식 규격: 응답 본문 64KB 이하. 여유를 두고 자른다.
MAX_RESPONSE_BYTES = int(os.getenv("MAX_RESPONSE_BYTES", str(60 * 1024)))

MAX_EVIDENCE = 5
MAX_RETRIEVED_IDS = 20

# 실행 로그 (docs/interfaces.md 4절). 쓸 수 없는 환경(예: 서버리스)에서는 표준 출력만 남긴다.
RUNS_DIR = os.getenv("RUNS_DIR", "runs")
RUN_ID = os.getenv("RUN_ID") or "server-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def _git_commit() -> str | None:
    for key in ("GIT_COMMIT", "VERCEL_GIT_COMMIT_SHA"):
        if os.getenv(key):
            return os.getenv(key)
    try:
        return subprocess.run(
            ["git", "rev-parse", "HEAD"], capture_output=True, text=True, timeout=5, check=True
        ).stdout.strip()
    except Exception:
        return None


COMMIT = _git_commit()

# 공식 평가 모델 (Portal 공지 "공식 평가 모델 사용 기준", API 규격 v2).
# 다른 모델을 보고하면 사전 테스트 FAIL. 응답 usage.model / usage.embedding_model에 이 값을 보고한다.
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-6-luna")
OPENAI_EMBEDDING_MODEL = os.getenv("OPENAI_EMBEDDING_MODEL", "text-embedding-3-small")

INDEX_VERSION = os.getenv("INDEX_VERSION", "v4.1-openai-1024")
# 청크·임베딩 테이블이 있는 DB 스키마. 기본(로컬)은 rag. Supabase 팀 계정처럼 스키마가 정해져 있으면
# .env의 DB_SCHEMA로 바꾼다 (예: DB_SCHEMA=p3_sangjae_rag).
DB_SCHEMA = os.getenv("DB_SCHEMA", "rag")
if not re.fullmatch(r"[a-z_][a-z0-9_]*", DB_SCHEMA):
    raise ValueError(f"DB_SCHEMA는 영문 소문자·숫자·밑줄만 쓸 수 있습니다: {DB_SCHEMA!r}")


def sql(text: str) -> str:
    """SQL 안의 rag.<테이블>을 DB_SCHEMA.<테이블>로 바꾼다 (기본 rag이면 그대로)."""
    return text.replace("rag.", f"{DB_SCHEMA}.")


# 정확 일치 답변 캐시 (#28, app/cache.py). off(기본) | memory | db. 공식 제출 서버에서는 off로 둔다.
ANSWER_CACHE = os.getenv("ANSWER_CACHE", "off")
if ANSWER_CACHE not in ("off", "memory", "db"):
    raise ValueError(f"ANSWER_CACHE는 off / memory / db 중 하나여야 합니다: {ANSWER_CACHE!r}")
# 질의 리라이트(동의어 덧붙이기, app/rewrite.py). 끄면 원질문 그대로 검색한다 (#28 4조합 실험용, 기본 켬)
REWRITE = os.getenv("REWRITE", "1") == "1"

PIPELINE_CONFIG = {
    "mode": os.getenv("PIPELINE_MODE", "hybrid"),
    "k": 5,
    "model": OPENAI_MODEL,
    "embedding_model": OPENAI_EMBEDDING_MODEL,
    "prompt_version": ("grounded-parts-v5-service-quotes" if os.getenv("PIPELINE_MODE", "hybrid") == "hybrid"
                       else "grounded-parts-v3-footnotes"),
    "index_version": INDEX_VERSION,
    "candidate_limits": {"bm25": 20, "vector": 20, "rrf": 20},
    "rrf_k": 60,
    # BM25 1위는 RRF 뒤에도 상위 k에 남긴다. 벡터 상위 20에 없는 BM25 1위가 RRF에서 6~14위로 밀려
    # Hit@5를 놓치던 문항(224문항 중 3개, 잃는 문항 0 — 저장 순위 모의 실험). 끄려면 BM25_TOP1_GUARD=0
    "bm25_top1_guard": os.getenv("BM25_TOP1_GUARD", "1") == "1",    "scope_completion": os.getenv("SCOPE_COMPLETION", "1") == "1",
    "selective_supplement": os.getenv("SELECTIVE_SUPPLEMENT", "0") == "1",
    "rewrite": REWRITE,
    "answer_cache": ANSWER_CACHE,
    "price_as_of": None,
}
