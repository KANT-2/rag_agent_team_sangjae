"""Brother RAG Agent 시연 화면 (#27).

    streamlit run ui/streamlit_app.py

공식 평가와 같은 POST /agent/invoke를 호출하고 질문·모델·답변·출처·상태·지연·토큰을 보여 준다.
서버(uvicorn app.main:app)를 먼저 켜 둔다. 서버 주소는 사이드바에서 바꾼다 (로컬·터널·Vercel).
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import httpx
import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from app.products import extract_products  # noqa: E402
from ui import view  # noqa: E402

st.set_page_config(page_title="Brother RAG Agent", layout="wide")


@st.cache_resource
def client() -> httpx.Client:
    return httpx.Client()


@st.cache_data
def chunk_titles() -> dict:
    return view.load_chunk_titles()


with st.sidebar:
    st.header("서버")
    base_url = st.text_input("API 주소", os.getenv("UI_API_URL", "http://127.0.0.1:8000"))
    if st.button("연결 확인"):
        if view.health(client(), base_url):
            st.success("/health 200 OK")
        else:
            st.error("서버에 연결할 수 없어요. uvicorn이 켜져 있는지, 주소가 맞는지 확인하세요.")
    st.caption("공식 평가와 같은 POST /agent/invoke를 호출해요. 응답 제한 60초.")
    st.divider()
    st.subheader("예시 질문")
    for q in view.EXAMPLES:
        if st.button(q, use_container_width=True):
            st.session_state["question"] = q

st.title("Brother 프린터 설명서 도우미")
st.caption("대상 10개 모델의 공식 설명서·빠른 설정 가이드에서 근거를 찾아 답하고, 근거가 없으면 답하지 않아요.")

question = st.text_area("질문", key="question", height=90,
                        placeholder="예: MFC-L2805DW ADF에 한 번에 몇 장 넣을 수 있나요?")
send = st.button("보내기", type="primary", disabled=not question.strip())

if send and question.strip():
    with st.spinner("설명서에서 근거를 찾는 중..."):
        result = view.ask(client(), base_url, question.strip())
    st.session_state.setdefault("history", []).insert(0, (question.strip(), result))

history = st.session_state.get("history", [])
if history:
    q, result = history[0]
    match = extract_products(q)
    status = view.status_of(result)
    body = result["body"] or {}
    usage = body.get("usage") or {}

    # 결과는 마지막으로 '보내기'한 질문의 것이다. 예시 버튼은 질문 칸만 채우므로, 칸이 바뀌었으면 알린다.
    if question.strip() and question.strip() != q:
        st.warning("아래 결과는 이전 질문에 대한 답이에요. 바뀐 질문은 **보내기**를 눌러야 답을 받아요.")
    st.markdown(f"**답한 질문** {q}")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("상태", status)
    c2.metric("지연", f"{result['latency_ms'] / 1000:.1f}초")
    c3.metric("토큰", f"{usage.get('total_tokens', 0):,}" if usage else "-",
              help=f"입력 {usage.get('input_tokens', '-')} · 출력 {usage.get('output_tokens', '-')}")
    c4.metric("근거", f"{len(body.get('evidence') or [])}개")

    models = ", ".join(match.products) or "인식된 모델 없음"
    if match.out_of_scope:
        models += f" (대상 밖: {', '.join(match.out_of_scope)})"
    st.markdown(f"**인식한 모델** {models}")

    if result["error"]:
        st.error(f"요청 실패: {result['error']}")
    else:
        box = st.warning if status == "거부" else st.info
        box(body.get("answer", ""))
        ev = view.evidence_rows(body)
        if ev:
            st.subheader("출처")
            for row in ev:
                link = f" · [PDF 열기]({row['링크']})" if row["링크"] else ""
                st.markdown(f"- **{row['문서']}** PDF {row['PDF 쪽']}쪽 — {row['제목']}{link}")
        with st.expander("검색 상위 5개 청크"):
            st.markdown(view.md_table(view.top_chunks(body, chunk_titles())) or "검색 결과 ID가 없어요.")
        with st.expander("응답 원문 (JSON)"):
            st.json(body)
    st.caption(f"request_id {result['request_id']} · 생성 모델 {usage.get('model', '-')} · "
               f"임베딩 {usage.get('embedding_model', '-')} · 캐시 {usage.get('cache_hit', '-')}")

    if len(history) > 1:
        st.divider()
        st.subheader("이전 질문")
        st.markdown(view.md_table([
            {"질문": hq[:60], "상태": view.status_of(hr), "지연(초)": f"{hr['latency_ms'] / 1000:.1f}",
             "근거": len((hr["body"] or {}).get("evidence") or [])}
            for hq, hr in history[1:10]
        ]))
