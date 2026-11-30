"""대시보드 진입점: 위쪽 메뉴(공식 제출 · 문항 테스트 · 더보기)를 만든다.

    streamlit run ui/streamlit_app.py      (Windows: .venv\Scripts\python -m streamlit run ui/streamlit_app.py)

화면은 ui/views/에 있다 (pages/라는 이름이면 Streamlit이 옛 사이드바 메뉴를 자동으로 만들어서 피함). 서버 주소 기본값은 UI_API_URL 환경변수.
"""
from __future__ import annotations

from pathlib import Path

import streamlit as st

HERE = Path(__file__).resolve().parent
st.set_page_config(page_title="Brother RAG Agent", layout="wide")
st.logo(str(HERE / "brand.svg"), size="large")
nav = st.navigation({
    "": [st.Page(HERE / "views/official.py", title="공식 제출", url_path="official", default=True),
         st.Page(HERE / "views/tests.py", title="문항 테스트", url_path="tests")],
    "더보기": [st.Page(HERE / "views/flowchart.py", title="제출 흐름 순서도", url_path="flow"),
              st.Page(HERE / "views/results_page.py", title="평가 결과 · 로그 비교", url_path="results"),
              st.Page(HERE / "views/demo.py", title="한 문항 시연", url_path="demo")],
}, position="top")
nav.run()
