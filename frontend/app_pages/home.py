"""Simple, welcoming Home page: upload a photo OR pick one of 4 examples."""

from __future__ import annotations

import html
from pathlib import Path

import streamlit as st

from data.mock_objects import ObjectAnalysis
from utils.state import (
    activate_history_entry,
    clear_staged_upload,
    process_uploaded_file,
)

page_refs = st.session_state.page_refs
st.session_state.setdefault("uploader_nonce", 0)

# --- Clean Header ---
st.html(
    """
    <div class="re-hero">
      <h1 class="re-hero-title">Reverse Engineer Everyday Objects</h1>
      <p class="re-hero-subtitle">
        Upload a photo of an everyday item&mdash;or click one of the 4 examples below&mdash;to
        explore what&rsquo;s inside, spin a 3D reference model, and learn how it works in plain English.
      </p>
    </div>
    """
)

# --- Clean Upload Box ---
with st.container(border=True, key="re_card_upload_box"):
    st.subheader("Option 1: Upload your own photo", icon=":material/cloud_upload:")
    up_col, prev_col = st.columns([1.2, 1.0], gap="large", vertical_alignment="center")

    with up_col:
        uploaded_file = st.file_uploader(
            "Drop a JPG, PNG, or WEBP photo here",
            type=["jpg", "jpeg", "png", "webp"],
            key=f"home_uploader_{st.session_state.uploader_nonce}",
        )

        if uploaded_file is not None:
            newly_analyzed = process_uploaded_file(uploaded_file)
            if newly_analyzed:
                st.switch_page(page_refs["dashboard"])

        if st.session_state.upload_error:
            st.error(st.session_state.upload_error, icon=":material/error:")

    with prev_col:
        staged_bytes = st.session_state.get("staged_image_bytes")
        staged_meta = st.session_state.get("staged_image_meta")
        active_result = st.session_state.get("analysis_result")

        if isinstance(staged_bytes, (bytes, bytearray)) and isinstance(staged_meta, dict) and st.session_state.get("current_image_hash"):
            st.image(staged_bytes, caption=staged_meta["filename"], width="stretch")
            if isinstance(active_result, dict):
                st.success(f"Identified: **{active_result.get('object_name', 'Object')}**")
            b1, b2 = st.columns(2, gap="small")
            with b1:
                if st.button(
                    "Explore Breakdown",
                    type="primary",
                    icon=":material/biotech:",
                    key="home_analyse_btn",
                    width="stretch",
                ):
                    st.switch_page(page_refs["dashboard"])
            with b2:
                if st.button(
                    "Remove",
                    type="secondary",
                    icon=":material/delete:",
                    key="home_remove_btn",
                    width="stretch",
                ):
                    clear_staged_upload()
                    st.session_state.uploader_nonce += 1
                    st.rerun()
        else:
            st.info("Your photo preview will appear here.", icon=":material/image:")
            if st.button(
                "Analyse Object",
                type="primary",
                icon=":material/biotech:",
                key="home_analyse_empty_btn",
                width="stretch",
            ):
                st.warning("Please upload a photo first, or pick one of the examples below.", icon=":material/warning:")

st.space("small")

# --- 4 Clean Sample Object Cards ---
st.subheader("Option 2: Pick an example to explore right away", icon=":material/explore:")

featured_ids = ["demo_dslr_camera", "demo_desk_fan", "demo_mechanical_keyboard", "demo_piston_engine"]
featured_entries = [
    next((h for h in st.session_state.analysis_history if h["history_id"] == hid), None)
    for hid in featured_ids
]
featured_entries = [e for e in featured_entries if e is not None]

ex_cols = st.columns(len(featured_entries), gap="medium")
for col, entry in zip(ex_cols, featured_entries):
    obj: ObjectAnalysis = entry["analysis"]
    with col:
        with st.container(border=True, key=f"re_card_demo_{entry['history_id']}"):
            img_path = Path(obj.reference_image_path)
            if img_path.is_file():
                st.image(str(img_path), width="stretch")
            st.markdown(f"**{obj.object_name}**")
            st.html(f'<div class="re-sample-summary">{html.escape(obj.plain_english_intro)}</div>')
            if st.button(
                "Explore",
                key=f"home_demo_{entry['history_id']}",
                type="primary",
                icon=":material/arrow_forward:",
                width="stretch",
            ):
                activate_history_entry(entry["history_id"])
                st.switch_page(page_refs["dashboard"])
