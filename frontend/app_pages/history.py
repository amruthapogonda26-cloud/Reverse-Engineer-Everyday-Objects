"""Simple session history list so users can switch between objects."""

from __future__ import annotations

import streamlit as st

from data.mock_objects import ObjectAnalysis
from utils.state import activate_history_entry

page_refs = st.session_state.page_refs
history = st.session_state.analysis_history

st.subheader("History", icon=":material/history:")
st.caption("Pick any sample or photo you uploaded during this session to open it again.")

for entry in history:
    obj: ObjectAnalysis = entry["analysis"]
    is_active = entry["history_id"] == st.session_state.active_history_id
    with st.container(border=True, key=f"re_card_hist_{entry['history_id']}"):
        img_col, info_col, act_col = st.columns([0.8, 2.7, 1.0], vertical_alignment="center")
        with img_col:
            if entry.get("image_bytes"):
                st.image(entry["image_bytes"], width="stretch")
        with info_col:
            st.markdown(f"**{obj.object_name}**")
            st.caption(f"{entry['source_label']} • {entry['timestamp']}")
            st.write(obj.plain_english_intro)
        with act_col:
            if st.button(
                "Opened" if is_active else "Open",
                type="primary" if not is_active else "secondary",
                key=f"hist_open_{entry['history_id']}",
                width="stretch",
            ):
                activate_history_entry(entry["history_id"])
                st.switch_page(page_refs["dashboard"])
