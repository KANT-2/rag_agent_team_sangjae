"""Live submission flowchart, refreshed on every Streamlit rerun."""
import sys
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from ui import theme
from ui.flowchart import render_html

theme.apply("제출 흐름 순서도")
st.caption("11/23~11/30 공식 제출 11회(일자별 10 + FINAL 1)")
components.html(render_html(ROOT), height=2600, scrolling=True)
