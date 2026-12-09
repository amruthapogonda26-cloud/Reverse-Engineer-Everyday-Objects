"""Digital Twin / Anatomy Studio 3D Viewer built on Streamlit CCv2 + Three.js."""

from __future__ import annotations

from dataclasses import asdict
from functools import lru_cache
from pathlib import Path
from typing import Callable

import streamlit as st
from streamlit.errors import StreamlitAPIException
from streamlit.runtime import Runtime

from data.mock_objects import ComponentItem, ModelAssetConfig, ObjectAnalysis
from utils.model_matcher import MatchedAssemblyPlan, match_object_to_3d_assembly

_STUDIO_DIR = Path(__file__).resolve().parent / "studio"
_MOUNT_CALLABLE = None


@lru_cache(maxsize=1)
def _load_studio_assets() -> tuple[str, str, str]:
    html_text = (_STUDIO_DIR / "viewer.html").read_text(encoding="utf-8")
    css_text = (_STUDIO_DIR / "viewer.css").read_text(encoding="utf-8")
    assemblies_js = (_STUDIO_DIR / "assemblies.js").read_text(encoding="utf-8")
    viewer_js = (_STUDIO_DIR / "viewer.js").read_text(encoding="utf-8")
    return html_text, css_text, f"{assemblies_js}\n\n{viewer_js}"


def _get_studio_mount():
    """Register the Digital Twin CCv2 component once per active Streamlit runtime."""
    global _MOUNT_CALLABLE
    if _MOUNT_CALLABLE is None or (
        Runtime.exists()
        and Runtime.instance().bidi_component_registry.get("reverse_engineer_digital_twin") is None
    ):
        html_text, css_text, js_text = _load_studio_assets()
        _MOUNT_CALLABLE = st.components.v2.component(
            "reverse_engineer_digital_twin",
            html=html_text,
            css=css_text,
            js=js_text,
        )
    return _MOUNT_CALLABLE


def render_3d_viewer_panel(
    model_asset: ModelAssetConfig,
    *,
    analysis: ObjectAnalysis | None = None,
    components: list[ComponentItem] | None = None,
    selected_component_id: str | None = None,
    selected_node_ref: str | None = None,
    key_prefix: str = "main_viewer",
    on_select_component: Callable[[str], None] | None = None,
) -> MatchedAssemblyPlan | None:
    """Render the interactive Digital Twin 3D studio synced to detected components."""
    obj_name = analysis.object_name if analysis else model_asset.label
    obj_cat = analysis.category if analysis else ""
    comp_list = analysis.components if analysis else (components or [])

    plan = match_object_to_3d_assembly(obj_name, obj_cat, comp_list)
    active_part_id = selected_component_id or (comp_list[0].id if comp_list else "")

    st.markdown("**Interactive 3D Reference Studio** *(Labels • X-Ray • Isolate • Explode 0–100%)*")

    payload = {
        "assembly_type": plan.assembly_type,
        "badge_text": plan.badge_text,
        "selected_part_id": active_part_id,
        "pins": [asdict(pin) for pin in plan.pins],
    }

    try:
        studio_mount = _get_studio_mount()
        result = studio_mount(
            key=f"{key_prefix}_digital_twin",
            data=payload,
            on_clicked_part_change=lambda: None,
        )
        clicked_part = getattr(result, "clicked_part", None)
        if clicked_part and clicked_part != st.session_state.get("selected_component_id"):
            if any(c.id == clicked_part for c in comp_list):
                if on_select_component is not None:
                    on_select_component(clicked_part)
                else:
                    st.session_state.selected_component_id = clicked_part
    except StreamlitAPIException:
        # Headless AppTest runs without a live Streamlit server Runtime fall back cleanly
        with st.container(border=True):
            st.info(
                f"**{plan.badge_text}** (`{plan.assembly_type}` • {len(plan.pins)} interactive 3D callout pins). "
                "Interactive WebGL studio renders when launched via `streamlit run app.py`.",
                icon=":material/view_in_ar:",
            )

    st.caption(
        f":material/info: **{plan.display_title}** — Visualizes typical sub-assemblies for learning; "
        "not an exact geometric scan of your photograph."
    )
    return plan
