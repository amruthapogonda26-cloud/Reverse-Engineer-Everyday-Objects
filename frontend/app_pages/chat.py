"""Standalone Chat wrapper delegating to the unified Explore Chat tab."""

from __future__ import annotations

import streamlit as st

from components.explore_tabs import render_chat_tab

analysis = st.session_state.active_analysis
st.subheader(f"Ask Questions — {analysis.object_name}", icon=":material/forum:")
render_chat_tab(analysis)
