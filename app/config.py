"""서버 설정. 값은 환경 변수(.env)로 바꿀 수 있다."""
import os
import subprocess
from datetime import datetime, timezone

from dotenv import load_dotenv

load_dotenv()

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

# 파이프라인 구성. 검색·생성이 연결되면 B와 함께 채운다.
PIPELINE_CONFIG = {
    "mode": os.getenv("PIPELINE_MODE", "stub"),
    "k": 5,
    "model": os.getenv("LLM_MODEL") or None,
    "prompt_version": None,
    "index_version": None,
    "price_as_of": None,
}
