"""Centralized Streamlit session state initialization and transitions."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

import streamlit as st

from data.mock_objects import (
    ObjectAnalysis,
    create_mock_analysis_for_upload,
    get_demo_objects,
)


def _read_bytes_safe(path_str: str) -> bytes | None:
    path = Path(path_str)
    if path.is_file():
        return path.read_bytes()
    return None


def _build_initial_history() -> list[dict[str, Any]]:
    """Seed temporary Phase 2/6 session history with built-in demo objects."""
    demos = get_demo_objects()
    history: list[dict[str, Any]] = []
    sample_times = {
        "dslr_camera": "Demo Preset • Intermediate",
        "desk_fan": "Demo Preset • Beginner",
        "smartwatch": "Demo Preset • Intermediate",
        "mechanical_keyboard": "Demo Preset • Beginner",
        "piston_engine": "Demo Preset • Intermediate",
        "bicycle": "Demo Preset • Beginner",
        "coffee_maker": "Demo Preset • Beginner",
        "analog_clock": "Demo Preset • Intermediate",
    }
    for key, obj in demos.items():
        history.append(
            {
                "history_id": f"demo_{key}",
                "analysis": obj,
                "image_bytes": _read_bytes_safe(obj.reference_image_path),
                "image_meta": {
                    "filename": Path(obj.reference_image_path).name,
                    "format": "PNG",
                    "width": 960,
                    "height": 720,
                    "mode": "RGB",
                    "size_kb": 45.0,
                },
                "source_label": "Built-in Demo Object",
                "timestamp": sample_times.get(key, "Demo Preset"),
            }
        )
    return history


def init_session_state() -> None:
    """Initialize all shared cross-page state keys once per browser session."""
    if "app_initialized" in st.session_state:
        return

    history = _build_initial_history()
    default_entry = history[0]
    default_analysis: ObjectAnalysis = default_entry["analysis"]

    st.session_state.app_initialized = True
    st.session_state.analysis_history = history
    st.session_state.active_history_id = default_entry["history_id"]
    st.session_state.active_analysis = default_analysis

    # Temporary upload staging (before user clicks "Analyse Object")
    st.session_state.staged_image_bytes = None
    st.session_state.staged_image_meta = None
    st.session_state.upload_error = None

    # Active reference image shown in the Dashboard
    st.session_state.active_image_bytes = default_entry["image_bytes"]
    st.session_state.active_image_meta = default_entry["image_meta"]

    # Interactive exploration state (scoped cleanly)
    st.session_state.selected_component_id = default_analysis.components[0].id
    st.session_state.working_steps_by_object = {default_entry["history_id"]: 0}
    st.session_state.working_step_index = 0
    st.session_state.compare_left_id = default_analysis.components[0].id
    st.session_state.compare_right_id = (
        default_analysis.components[1].id
        if len(default_analysis.components) > 1
        else default_analysis.components[0].id
    )
    st.session_state.viewer_camera_angle = "Isometric"
    st.session_state.viewer_auto_rotate = True
    st.session_state.viewer_zoom_delta = 0

    # Per-session chat history keyed by history_id
    st.session_state.chat_histories = {}


def get_active_step_index(total_steps: int) -> int:
    """Return the bounded 0-based working step index for the active object."""
    if total_steps <= 0:
        return 0
    hid = st.session_state.get("active_history_id", "default")
    step_map: dict[str, int] = st.session_state.setdefault("working_steps_by_object", {})
    raw_idx = step_map.get(hid, 0)
    bounded = max(0, min(raw_idx, total_steps - 1))
    step_map[hid] = bounded
    st.session_state.working_step_index = bounded
    return bounded


def set_active_step_index(new_index: int, total_steps: int) -> None:
    """Update the bounded 0-based working step index for the active object."""
    if total_steps <= 0:
        return
    hid = st.session_state.get("active_history_id", "default")
    step_map: dict[str, int] = st.session_state.setdefault("working_steps_by_object", {})
    bounded = max(0, min(new_index, total_steps - 1))
    step_map[hid] = bounded
    st.session_state.working_step_index = bounded


def select_component(component_id: str) -> None:
    """Callback-safe helper to select a component without resetting page scroll."""
    st.session_state.selected_component_id = component_id


def activate_history_entry(history_id: str) -> bool:
    """Switch active dashboard context cleanly and reset its stepper to Step 1."""
    for entry in st.session_state.analysis_history:
        if entry["history_id"] == history_id:
            analysis: ObjectAnalysis = entry["analysis"]
            st.session_state.active_history_id = history_id
            st.session_state.active_analysis = analysis
            st.session_state.active_image_bytes = entry["image_bytes"]
            st.session_state.active_image_meta = entry["image_meta"]
            st.session_state.selected_component_id = analysis.components[0].id
            set_active_step_index(0, len(analysis.working_steps))
            st.session_state.compare_left_id = analysis.components[0].id
            st.session_state.compare_right_id = (
                analysis.components[1].id
                if len(analysis.components) > 1
                else analysis.components[0].id
            )
            st.session_state.viewer_camera_angle = "Isometric"
            return True
    return False


def run_mock_analysis_on_staged_upload() -> str | None:
    """Create a mock ObjectAnalysis for the staged uploaded image and record it in session history."""
    img_bytes = st.session_state.get("staged_image_bytes")
    meta = st.session_state.get("staged_image_meta")
    if not img_bytes or not meta:
        return None

    analysis = create_mock_analysis_for_upload(
        filename=meta["filename"],
        width=meta["width"],
        height=meta["height"],
    )
    history_id = f"session_{len(st.session_state.analysis_history) + 1}_{datetime.now().strftime('%H%M%S')}"
    new_entry = {
        "history_id": history_id,
        "analysis": analysis,
        "image_bytes": img_bytes,
        "image_meta": meta,
        "source_label": "Uploaded Photo (Phase 2 Mock)",
        "timestamp": datetime.now().strftime("Today, %I:%M %p"),
    }
    st.session_state.analysis_history.insert(0, new_entry)
    activate_history_entry(history_id)
    return history_id


def clear_staged_upload() -> None:
    """Remove staged uploaded image without disrupting active history."""
    st.session_state.staged_image_bytes = None
    st.session_state.staged_image_meta = None
    st.session_state.upload_error = None


def select_component_by_node_ref(node_name: str) -> str | None:
    """Map a clicked 3D mesh node name back to a matching component ID."""
    analysis: ObjectAnalysis = st.session_state.active_analysis
    for comp in analysis.components:
        if comp.model_node_ref == node_name:
            st.session_state.selected_component_id = comp.id
            return comp.id
    return None
