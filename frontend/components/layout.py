"""Shared layout helpers, CSS loader, calm notice bar, and minimal sidebar."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import streamlit as st

from data.mock_objects import ObjectAnalysis
from utils.state import activate_history_entry

STYLES_PATH = Path(__file__).resolve().parent.parent / "styles" / "theme.css"


def inject_global_styles() -> None:
    """Load the centralized dark-studio stylesheet."""
    if STYLES_PATH.is_file():
        st.html(STYLES_PATH)


def render_epistemic_disclaimer(analysis: ObjectAnalysis, *, compact: bool = False) -> None:
    """Show a single calm, easy-to-read note about live AI vs. demo mode and hidden parts."""
    active_result = st.session_state.get("analysis_result") or {}
    is_demo = bool(active_result.get("is_demo", True))
    mode = "Interactive demo mode" if is_demo else "Live AI visual analysis"
    st.caption(
        f":material/info: **{mode}:** Parts marked *HIDDEN INSIDE* are inferred from typical engineering designs "
        "rather than directly visible, and the 3D assembly is a spatial guide rather than an exact CAD scan."
    )


def render_sidebar_workspace(page_refs: dict[str, Any]) -> None:
    """Keep the sidebar super light—just quick object switching and upload."""
    with st.sidebar:
        st.markdown("### Switch Object")
        history = st.session_state.analysis_history
        short_names = {
            "demo_dslr_camera": "DSLR Camera",
            "demo_desk_fan": "Desk Fan",
            "demo_smartwatch": "Smartwatch",
            "demo_mechanical_keyboard": "Mechanical Keyboard",
            "demo_piston_engine": "Piston Engine",
            "demo_bicycle": "Bicycle",
            "demo_coffee_maker": "Coffee Maker",
            "demo_analog_clock": "Analog Clock",
        }
        for item in history[:10]:
            obj: ObjectAnalysis = item["analysis"]
            is_active = item["history_id"] == st.session_state.active_history_id
            label = short_names.get(item["history_id"], obj.object_name)
            if st.button(
                label,
                key=f"sb_switch_{item['history_id']}",
                type="primary" if is_active else "secondary",
                width="stretch",
            ):
                activate_history_entry(item["history_id"])
                st.switch_page(page_refs["dashboard"])

        st.space("small")
        if st.button(
            "Upload New Photo",
            key="sb_go_home",
            icon=":material/add_a_photo:",
            width="stretch",
        ):
            st.switch_page(page_refs["home"])
