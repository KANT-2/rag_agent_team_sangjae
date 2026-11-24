"""시연 화면(#27)의 화면 밖 로직: API 호출과 표시용 정리. Streamlit 없이 테스트한다."""
from __future__ import annotations

import json
import time
import uuid
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parent.parent
CHUNKS = ROOT / "data" / "chunks" / "chunks.jsonl"
TIME_LIMIT_S = 60.0

DOC_NAMES = {
    "MAN-INKJET-CVT830": "잉크젯 설명서",
    "MAN-LASER-CVL2508": "흑백 레이저 설명서",
    "QSG-INKJET-CVT830": "잉크젯 빠른 설정 가이드",
    "QSG-LASER-CVL2480": "흑백 레이저 빠른 설정 가이드",
}

EXAMPLES = [
    "MFC-L2805DW의 피크 소비 전력은 얼마입니까?",
    "HL-L2464DW와 MFC-L2805DW 중 유선 LAN(이더넷)을 지원하는 모델은 무엇입니까?",
    "MFC-T930DW 잉크병을 처음 끼울 때 어떤 소리가 나나요?",
    "MFC-L2805DW 가격이 얼마예요?",
]


def ask(client: httpx.Client, base_url: str, question: str, time_limit_s: float = TIME_LIMIT_S) -> dict:
    """공식 Runner와 같은 방식으로 /agent/invoke를 한 번 호출한다."""
    request_id = f"ui-{uuid.uuid4().hex[:12]}"
    started = time.perf_counter()
    result = {"request_id": request_id, "body": None, "error": None, "http_status": None}
    try:
        r = client.post(base_url.rstrip("/") + "/agent/invoke",
                        json={"question": question, "request_id": request_id}, timeout=time_limit_s)
        result["http_status"] = r.status_code
        if r.status_code == 200:
            result["body"] = r.json()
        else:
            result["error"] = f"HTTP {r.status_code}"
    except httpx.TimeoutException:
        result["error"] = f"{time_limit_s:.0f}초 안에 응답 없음"
    except httpx.HTTPError as e:
        result["error"] = f"서버에 연결할 수 없음 ({type(e).__name__})"
    except ValueError:
        result["error"] = "응답이 JSON이 아님"
    result["latency_ms"] = round((time.perf_counter() - started) * 1000, 1)
    return result


def health(client: httpx.Client, base_url: str) -> bool:
    try:
        r = client.get(base_url.rstrip("/") + "/health", timeout=5)
        return r.status_code == 200 and r.json() == {"status": "ok"}
    except (httpx.HTTPError, ValueError):
        return False


def status_of(result: dict) -> str:
    if result["error"]:
        return "오류"
    return "거부" if result["body"].get("abstained") else "답변"


def evidence_rows(body: dict) -> list[dict]:
    rows = []
    for e in body.get("evidence") or []:
        doc = e.get("document_id", "")
        rows.append({"문서": DOC_NAMES.get(doc, doc), "PDF 쪽": e.get("pdf_page"),
                     "제목": e.get("title") or "", "링크": e.get("url") or ""})
    return rows


def load_chunk_titles(path: Path = CHUNKS) -> dict[str, dict]:
    if not path.exists():
        return {}
    out = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            c = json.loads(line)
            out[c["chunk_id"]] = {"title": c.get("title", ""), "pdf_page": c.get("pdf_page")}
    return out


def top_chunks(body: dict, titles: dict, k: int = 5) -> list[dict]:
    rows = []
    for rank, cid in enumerate((body.get("retrieved_chunk_ids") or [])[:k], 1):
        doc = cid.split("#")[0]
        meta = titles.get(cid, {})
        rows.append({"순위": rank, "문서": DOC_NAMES.get(doc, doc), "PDF 쪽": meta.get("pdf_page", ""),
                     "제목": meta.get("title", ""), "chunk_id": cid})
    return rows


def md_table(rows: list[dict]) -> str:
    """Streamlit 표(st.dataframe)는 pyarrow가 필요한데 Windows 스마트 앱 컨트롤이 DLL을 막아 Markdown 표로 그린다."""
    if not rows:
        return ""
    cols = list(rows[0])
    cell = lambda v: str(v if v is not None else "").replace("|", "/").replace("\n", " ")
    lines = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    lines += ["| " + " | ".join(cell(r[c]) for c in cols) + " |" for r in rows]
    return "\n".join(lines)
