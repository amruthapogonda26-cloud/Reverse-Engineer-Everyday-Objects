"""Standalone Working Principle wrapper delegating to the unified Explore Steps tab."""

from __future__ import annotations

import streamlit as st

from components.explore_tabs import render_steps_tab

analysis = st.session_state.active_analysis
st.subheader(f"How It Works — {analysis.object_name}", icon=":material/playlist_play:")
render_steps_tab(analysis)
