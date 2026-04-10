"""Main Streamlit app – multi-page entry point."""
from __future__ import annotations

import sys
import os

# Ensure the repo root is on sys.path when running `streamlit run ui/app.py`
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import streamlit as st

# ── Page config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="AgenticDevAgency",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Sidebar navigation ────────────────────────────────────────────────────────
with st.sidebar:
    st.image(
        "https://raw.githubusercontent.com/langchain-ai/langgraph/main/docs/static/img/langgraph_logo.png",
        width=160,
    )
    st.title("AgenticDevAgency")
    st.caption("Fully autonomous AI software team")
    st.divider()

    page = st.radio(
        "Navigate",
        ["🚀 New Project", "📂 Project History", "⚙️ Settings"],
        label_visibility="collapsed",
        key="sidebar_nav",
    )

    st.divider()
    st.caption(
        "Powered by [LangGraph](https://github.com/langchain-ai/langgraph) + LLM of choice"
    )

# ── Page routing ──────────────────────────────────────────────────────────────
if page == "🚀 New Project":
    from ui.pages.new_project import run
    run()

elif page == "📂 Project History":
    from ui.pages.project_history import run
    run()

elif page == "⚙️ Settings":
    from ui.pages.settings_page import run
    run()
