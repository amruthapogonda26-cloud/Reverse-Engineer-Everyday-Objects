"""Standalone Components wrapper delegating to the unified Explore Parts tab."""

from __future__ import annotations

import streamlit as st

from components.explore_tabs import render_parts_tab

analysis = st.session_state.active_analysis
st.subheader(f"Parts — {analysis.object_name}", icon=":material/view_module:")
render_parts_tab(analysis)
