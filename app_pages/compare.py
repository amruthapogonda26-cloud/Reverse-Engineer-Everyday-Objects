"""Standalone Compare wrapper delegating to the unified Explore Compare tab."""

from __future__ import annotations

import streamlit as st

from components.explore_tabs import render_compare_tab

analysis = st.session_state.active_analysis
st.subheader(f"Compare Two Parts — {analysis.object_name}", icon=":material/compare_arrows:")
render_compare_tab(analysis)
