"""Main entry point with clean 3-page navigation: Home, Explore, and History."""

from __future__ import annotations

import streamlit as st

from components.layout import inject_global_styles, render_sidebar_workspace
from utils.state import init_session_state

st.set_page_config(
    page_title="Reverse Engineer Everyday Objects",
    page_icon=":material/precision_manufacturing:",
    layout="wide",
    initial_sidebar_state="collapsed",
)

init_session_state()
inject_global_styles()

page_refs = {
    "home": st.Page("app_pages/home.py", title="Home", icon=":material/home:", default=True),
    "dashboard": st.Page("app_pages/dashboard.py", title="Explore", icon=":material/view_in_ar:"),
    "history": st.Page("app_pages/history.py", title="History", icon=":material/history:"),
}

st.session_state.page_refs = page_refs

current_page = st.navigation(list(page_refs.values()), position="top")
render_sidebar_workspace(page_refs)
current_page.run()
