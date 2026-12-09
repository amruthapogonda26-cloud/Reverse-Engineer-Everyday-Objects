"""Centralized Streamlit session state initialization, upload hashing, and transitions."""

from __future__ import annotations

import hashlib
from datetime import datetime
from pathlib import Path
from typing import Any

import streamlit as st

from data.mock_objects import (
    ComponentItem,
    ModelAssetConfig,
    ObjectAnalysis,
    WorkingStep,
    get_demo_objects,
)
from services.vision_ai import analyze_image_with_vision_llm, demo_to_analysis_result
from utils.image_utils import validate_and_process_image


def _read_bytes_safe(path_str: str) -> bytes | None:
    path = Path(path_str)
    if path.is_file():
        return path.read_bytes()
    return None


def analysis_result_to_object_analysis(result: dict[str, Any]) -> ObjectAnalysis:
    """Build an ObjectAnalysis dataclass view from a dynamic Vision LLM analysis_result dict."""
    parts = result.get("parts") or []
    components: list[ComponentItem] = []
    for idx, p in enumerate(parts):
        if not isinstance(p, dict):
            continue
        vis_raw = str(p.get("visibility") or "VISIBLE IN PHOTO").upper()
        vis = "inferred" if "HIDDEN" in vis_raw or "INFERRED" in vis_raw else "visible"
        conf_float = float(p.get("confidence", 0.85))
        conf_pct = max(0, min(100, int(round(conf_float * 100))))
        conf_tier = "High" if conf_pct >= 80 else ("Medium" if conf_pct >= 55 else "Low")
        mat_str = str(p.get("material") or "Composite")
        materials = [m.strip() for m in mat_str.split(",") if m.strip()] or [mat_str]
        desc = str(p.get("description") or p.get("function") or "")
        func = str(p.get("function") or desc)
        components.append(
            ComponentItem(
                id=str(p.get("id") or f"part_{idx + 1}"),
                name=str(p.get("name") or f"Part {idx + 1}"),
                icon=":material/visibility:" if vis == "visible" else ":material/psychology:",
                short_tag=str(p.get("shape") or "part").title(),
                visibility=vis,
                confidence=conf_tier,
                confidence_pct=conf_pct,
                difficulty="Beginner",
                plain_english=desc,
                analogy=str(p.get("analogy") or f"Performs the role: {func}"),
                purpose=func,
                working_principle=str(p.get("working_principle") or func),
                likely_materials=materials,
                material_notes=str(p.get("material_notes") or f"Identified material: {mat_str}"),
                uncertainty_note=str(
                    p.get("uncertainty_note")
                    or (
                        "Observed directly in the uploaded photograph."
                        if vis == "visible"
                        else "Hidden inside the enclosure; inferred from typical engineering design."
                    )
                ),
                model_node_ref=str(p.get("id") or f"part_{idx + 1}"),
            )
        )

    steps: list[WorkingStep] = []
    for idx, s in enumerate(result.get("working_principle_steps") or []):
        if not isinstance(s, dict):
            continue
        explanation = str(s.get("explanation") or s.get("description") or "")
        steps.append(
            WorkingStep(
                step_number=int(s.get("step_number", idx + 1)),
                title=str(s.get("title") or f"Step {idx + 1}"),
                description=explanation,
                analogy=str(s.get("analogy") or ""),
                student_takeaway=str(s.get("student_takeaway") or explanation),
                energy_flow=str(s.get("energy_flow") or ""),
                involved_component_ids=[str(cid) for cid in (s.get("involved_component_ids") or [])],
            )
        )

    object_name = str(result.get("object_name") or "Analyzed Object")
    obj_id = str(result.get("object_id") or object_name.lower().replace(" ", "_"))
    avg_conf = (
        int(round(sum(c.confidence_pct for c in components) / len(components)))
        if components
        else 85
    )
    id_tier = "High" if avg_conf >= 80 else ("Medium" if avg_conf >= 55 else "Low")

    return ObjectAnalysis(
        object_id=obj_id,
        object_name=object_name,
        category=str(result.get("category") or "Everyday Object"),
        difficulty_level="Beginner",
        summary=str(result.get("summary") or result.get("one_line_summary") or ""),
        plain_english_intro=str(result.get("one_line_summary") or ""),
        identification_confidence=id_tier,
        identification_confidence_pct=avg_conf,
        reference_image_path="",
        model_asset=ModelAssetConfig(
            source_type="ai_generated",
            asset_path="",
            label=f"{object_name} Procedural 3D Assembly",
            note=(
                "Dynamically generated procedural 3D assembly matching the uploaded object's "
                "identified parts; illustrative spatial aid rather than an exact CAD scan."
            ),
            is_exact_reconstruction=False,
            supports_node_selection=True,
        ),
        components=components,
        working_steps=steps,
        starter_questions=list(result.get("starter_questions") or []),
        is_mock_for_upload=bool(result.get("is_demo", False)),
    )


def _build_initial_history() -> list[dict[str, Any]]:
    """Seed Explore sample presets (used ONLY when explicitly selected via Demo/Explore)."""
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
                "analysis_result": demo_to_analysis_result(obj),
                "image_bytes": _read_bytes_safe(obj.reference_image_path),
                "image_meta": {
                    "filename": Path(obj.reference_image_path).name,
                    "format": "PNG",
                    "width": 960,
                    "height": 720,
                    "mode": "RGB",
                    "size_kb": 45.0,
                },
                "image_hash": None,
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
    st.session_state["analysis_result"] = default_entry["analysis_result"]
    st.session_state["current_image_hash"] = None

    # Temporary upload staging
    st.session_state.staged_image_bytes = None
    st.session_state.staged_image_meta = None
    st.session_state.upload_error = None

    # Active reference image shown in the Dashboard
    st.session_state.active_image_bytes = default_entry["image_bytes"]
    st.session_state.active_image_meta = default_entry["image_meta"]

    # Interactive exploration state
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

    st.session_state.chat_histories = {}
    st.session_state.backend_sessions = {}
    st.session_state.compare_results_cache = {}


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
            result_dict = entry.get("analysis_result") or demo_to_analysis_result(analysis)
            st.session_state.active_history_id = history_id
            st.session_state.active_analysis = analysis
            st.session_state["analysis_result"] = result_dict
            st.session_state["current_image_hash"] = entry.get("image_hash")
            st.session_state.active_image_bytes = entry["image_bytes"]
            st.session_state.active_image_meta = entry["image_meta"]
            parts = result_dict.get("parts") or []
            if parts:
                st.session_state.selected_component_id = parts[0]["id"]
                st.session_state.compare_left_id = parts[0]["id"]
                st.session_state.compare_right_id = (
                    parts[1]["id"] if len(parts) > 1 else parts[0]["id"]
                )
            elif analysis.components:
                st.session_state.selected_component_id = analysis.components[0].id
                st.session_state.compare_left_id = analysis.components[0].id
                st.session_state.compare_right_id = (
                    analysis.components[1].id
                    if len(analysis.components) > 1
                    else analysis.components[0].id
                )
            set_active_step_index(0, len(result_dict.get("working_principle_steps") or analysis.working_steps))
            st.session_state.viewer_camera_angle = "Isometric"
            return True
    return False


def process_uploaded_file(uploaded_file: Any) -> bool:
    """Hash uploaded_file bytes, invalidate stale state on change, and run Vision LLM.

    Never falls back to any demo/fan data. Displays st.error and calls st.stop() on failure.
    Returns True when a new upload was analyzed during this run.
    """
    if uploaded_file is None:
        return False

    raw_bytes = uploaded_file.getvalue()
    image_hash = hashlib.sha256(raw_bytes).hexdigest()

    if image_hash == st.session_state.get("current_image_hash") and st.session_state.get("analysis_result") is not None:
        return False

    # 1. Immediately clear old analysis state & save new hash
    st.session_state["analysis_result"] = None
    st.session_state["current_image_hash"] = image_hash
    st.session_state.upload_error = None

    # 2. Validate & normalize image bytes
    processed_bytes, meta, err = validate_and_process_image(uploaded_file)
    if err or processed_bytes is None or meta is None:
        st.session_state.upload_error = err or "Invalid image file."
        st.session_state.staged_image_bytes = None
        st.session_state.staged_image_meta = None
        st.error(f"Analysis failed: {st.session_state.upload_error}")
        st.stop()

    st.session_state.staged_image_bytes = processed_bytes
    st.session_state.staged_image_meta = meta

    mime_type = getattr(uploaded_file, "type", None) or (
        "image/png" if str(meta.get("format", "")).upper() == "PNG" else "image/jpeg"
    )

    # 3. Trigger fresh Vision LLM analysis (no hardcoded fan fallback!)
    try:
        with st.spinner("Reverse engineering uploaded object..."):
            result = analyze_image_with_vision_llm(
                image_bytes=processed_bytes,
                mime_type=mime_type,
                filename=str(meta["filename"]),
            )
    except Exception as exc:  # noqa: BLE001
        st.session_state["analysis_result"] = None
        st.error(f"Analysis failed: {exc}")
        st.stop()

    analysis = analysis_result_to_object_analysis(result)
    history_id = f"upload_{image_hash[:12]}_{datetime.now().strftime('%H%M%S')}"
    new_entry = {
        "history_id": history_id,
        "analysis": analysis,
        "analysis_result": result,
        "image_bytes": processed_bytes,
        "image_meta": meta,
        "image_hash": image_hash,
        "source_label": f"Live Gemini Vision ({result.get('model_used', 'gemini-4-hydrogen')})",
        "timestamp": datetime.now().strftime("Today, %I:%M %p"),
    }
    st.session_state.analysis_history.insert(0, new_entry)
    st.session_state.setdefault("chat_histories", {})[history_id] = []
    activate_history_entry(history_id)
    return True


def clear_staged_upload() -> None:
    """Remove staged uploaded image and hash without breaking demo history."""
    st.session_state.staged_image_bytes = None
    st.session_state.staged_image_meta = None
    st.session_state.upload_error = None
    st.session_state["current_image_hash"] = None


def select_component_by_node_ref(node_name: str) -> str | None:
    """Map a clicked 3D node ID back to a matching component ID."""
    result = st.session_state.get("analysis_result") or {}
    for p in result.get("parts") or []:
        if p.get("id") == node_name:
            st.session_state.selected_component_id = p["id"]
            return p["id"]
    analysis: ObjectAnalysis = st.session_state.active_analysis
    for comp in analysis.components:
        if comp.model_node_ref == node_name or comp.id == node_name:
            st.session_state.selected_component_id = comp.id
            return comp.id
    return None
