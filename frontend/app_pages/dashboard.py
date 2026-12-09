"""Clean Explore workspace: Photo + 3D Model on top, 4 simple tabs below."""

from __future__ import annotations

import streamlit as st

from components.explore_tabs import (
    render_chat_tab,
    render_compare_tab,
    render_parts_tab,
    render_steps_tab,
)
from components.layout import render_epistemic_disclaimer
from components.viewer_3d import render_3d_viewer_panel
from data.mock_objects import ObjectAnalysis
from utils.state import process_uploaded_file

analysis_result = st.session_state.get("analysis_result")
if not isinstance(analysis_result, dict):
    st.info("No active object analysis. Upload a photo or select a demo object on Home.")
    st.stop()

analysis: ObjectAnalysis = st.session_state.active_analysis

# --- Simple Header ---
st.subheader(analysis_result.get("object_name", analysis.object_name), icon=":material/biotech:")
st.write(analysis_result.get("one_line_summary", analysis.plain_english_intro))
render_epistemic_disclaimer(analysis)

# --- Side-by-Side: Your Photo vs 3D Reference Model ---
photo_col, model_col = st.columns(2, gap="large")

with photo_col:
    with st.container(border=True, key="re_card_photo_panel"):
        st.markdown("**Reference Photo** *(What you uploaded / selected)*")
        img_bytes = st.session_state.get("active_image_bytes")
        img_meta = st.session_state.get("active_image_meta") or {}

        if img_bytes:
            st.image(img_bytes, width="stretch")
            st.caption(f"Image: {img_meta.get('filename', 'Sample image')}")
        else:
            st.info("No photo loaded.", icon=":material/image_not_supported:")

        st.session_state.setdefault("dash_uploader_nonce", 0)
        with st.expander("Change photo"):
            quick_file = st.file_uploader(
                "Choose a different photo",
                type=["jpg", "jpeg", "png", "webp"],
                key=f"dash_quick_upload_{st.session_state.dash_uploader_nonce}",
            )
            if quick_file is not None:
                if process_uploaded_file(quick_file):
                    st.session_state.dash_uploader_nonce += 1
                    st.rerun()

with model_col:
    with st.container(border=True, key="re_card_model_panel"):
        selected_comp = next(
            (c for c in analysis.components if c.id == st.session_state.selected_component_id),
            analysis.components[0],
        )
        render_3d_viewer_panel(
            analysis.model_asset,
            analysis=analysis,
            selected_component_id=selected_comp.id,
            selected_node_ref=selected_comp.model_node_ref,
            key_prefix=f"dash_{analysis.object_id}",
        )

st.space("small")

# --- 4 Simple Tabs ---
tab_parts, tab_steps, tab_compare, tab_chat = st.tabs(
    [
        ":material/view_module: Parts",
        ":material/playlist_play: How It Works",
        ":material/compare_arrows: Compare Two Parts",
        ":material/forum: Ask Questions",
    ]
)

with tab_parts:
    render_parts_tab(analysis)

with tab_steps:
    render_steps_tab(analysis)

with tab_compare:
    render_compare_tab(analysis)

with tab_chat:
    render_chat_tab(analysis)
