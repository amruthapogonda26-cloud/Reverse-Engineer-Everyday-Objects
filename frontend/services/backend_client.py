"""HTTP client connecting the Streamlit frontend to the FastAPI AI backend."""

from __future__ import annotations

import os
from dataclasses import asdict
from typing import Any

import httpx

from data.mock_objects import (
    MODELS_DIR,
    ComponentItem,
    ModelAssetConfig,
    ObjectAnalysis,
    WorkingStep,
)
from utils.model_matcher import detect_assembly_type

BACKEND_URL = os.getenv("REOD_BACKEND_URL", "http://127.0.0.1:8000").strip().rstrip("/")
OFFLINE_DEMO = os.getenv("REOD_OFFLINE_DEMO", "").strip().lower() in ("1", "true", "yes")

_ASSEMBLY_TO_GLB = {
    "camera": MODELS_DIR / "bicycle_demo.glb",
    "smartwatch": MODELS_DIR / "analog_clock.glb",
    "desk_fan": MODELS_DIR / "desk_fan.glb",
    "mechanical_keyboard": MODELS_DIR / "mechanical_keyboard.glb",
    "bicycle": MODELS_DIR / "bicycle_demo.glb",
}


def _is_backend_configured() -> bool:
    return bool(BACKEND_URL) and not OFFLINE_DEMO


def _client_timeout(read_timeout: float) -> httpx.Timeout:
    return httpx.Timeout(read_timeout, connect=0.5)


def serialize_object_analysis(analysis: ObjectAnalysis) -> dict[str, Any]:
    """Convert a frontend ObjectAnalysis dataclass into backend-compatible JSON."""
    payload = asdict(analysis)
    payload["overview"] = analysis.plain_english_intro or analysis.summary
    payload["overall_working_principle"] = (
        " -> ".join(s.title for s in analysis.working_steps)
        if analysis.working_steps
        else analysis.summary
    )
    return payload


def deserialize_object_analysis(
    data: dict[str, Any],
    *,
    is_mock_fallback: bool = False,
) -> ObjectAnalysis:
    """Convert a backend ObjectAnalysisSummary dict into a frontend ObjectAnalysis."""
    object_name = str(data.get("object_name") or "Everyday Object")
    category = str(data.get("category") or "Everyday Object")

    components: list[ComponentItem] = []
    for idx, comp in enumerate(data.get("components") or []):
        if not isinstance(comp, dict):
            continue
        materials = comp.get("likely_materials") or (
            [comp["material"]] if comp.get("material") else ["Composite / Metal"]
        )
        purpose = str(comp.get("purpose") or comp.get("function") or "Supports operation.")
        components.append(
            ComponentItem(
                id=str(comp.get("id") or f"part_{idx + 1}"),
                name=str(comp.get("name") or f"Part {idx + 1}"),
                icon=str(comp.get("icon") or ":material/settings:"),
                short_tag=str(comp.get("short_tag") or "Core Part"),
                visibility="inferred" if comp.get("visibility") == "inferred" else "visible",
                confidence=comp.get("confidence") if comp.get("confidence") in ("High", "Medium", "Low") else "Medium",
                confidence_pct=int(comp.get("confidence_pct", 80)),
                difficulty=comp.get("difficulty") if comp.get("difficulty") in ("Beginner", "Intermediate", "Advanced") else "Beginner",
                plain_english=str(comp.get("plain_english") or purpose),
                analogy=str(comp.get("analogy") or f"Works like a dedicated part handling: {purpose.lower()}"),
                purpose=purpose,
                working_principle=str(comp.get("working_principle") or purpose),
                likely_materials=[str(m) for m in materials],
                material_notes=str(comp.get("material_notes") or f"Commonly made from {', '.join(str(m) for m in materials)}."),
                uncertainty_note=str(comp.get("uncertainty_note") or "Identified by AI visual analysis."),
                model_node_ref=comp.get("model_node_ref"),
            )
        )

    steps: list[WorkingStep] = []
    for idx, step in enumerate(data.get("working_steps") or []):
        if not isinstance(step, dict):
            continue
        steps.append(
            WorkingStep(
                step_number=int(step.get("step_number", idx + 1)),
                title=str(step.get("title") or f"Step {idx + 1}"),
                description=str(step.get("description") or ""),
                analogy=str(step.get("analogy") or ""),
                student_takeaway=str(step.get("student_takeaway") or step.get("description") or ""),
                energy_flow=str(step.get("energy_flow") or ""),
                involved_component_ids=[str(cid) for cid in (step.get("involved_component_ids") or [])],
            )
        )

    assembly_type = detect_assembly_type(object_name, category)
    candidate_glb = _ASSEMBLY_TO_GLB.get(assembly_type)
    if "coffee" in object_name.lower():
        candidate_glb = MODELS_DIR / "coffee_maker.glb"
    asset_path = str(candidate_glb) if candidate_glb and candidate_glb.is_file() else ""

    raw_asset = data.get("model_asset") or {}
    model_asset = ModelAssetConfig(
        source_type="matched_library" if asset_path else "demo_placeholder",
        asset_path=asset_path,
        label=str(raw_asset.get("label") or f"{object_name} Reference 3D Model"),
        note=str(
            raw_asset.get("note")
            or "Illustrative 3D reference model matched to object category; not an exact scan of the photo."
        ),
        is_exact_reconstruction=False,
        supports_node_selection=True,
    )

    return ObjectAnalysis(
        object_id=str(data.get("object_id") or "analyzed_object"),
        object_name=object_name,
        category=category,
        difficulty_level=data.get("difficulty_level") if data.get("difficulty_level") in ("Beginner", "Intermediate", "Advanced") else "Beginner",
        summary=str(data.get("summary") or data.get("overview") or f"AI analysis of {object_name}."),
        plain_english_intro=str(data.get("plain_english_intro") or data.get("overview") or f"Reverse-engineered breakdown of {object_name}."),
        identification_confidence=data.get("identification_confidence") if data.get("identification_confidence") in ("High", "Medium", "Low") else "High",
        identification_confidence_pct=int(data.get("identification_confidence_pct", 88)),
        reference_image_path=str(data.get("reference_image_path") or ""),
        model_asset=model_asset,
        components=components,
        working_steps=steps,
        starter_questions=[str(q) for q in (data.get("starter_questions") or [])],
        is_mock_for_upload=bool(data.get("is_mock_for_upload", is_mock_fallback)),
    )


def check_backend_status(timeout: float = 1.0) -> dict[str, Any] | None:
    """Return /api/v1/ai/status payload if the FastAPI backend is reachable."""
    if not _is_backend_configured():
        return None
    try:
        resp = httpx.get(f"{BACKEND_URL}/api/v1/ai/status", timeout=_client_timeout(timeout))
        if resp.status_code == 200:
            return resp.json()
    except httpx.HTTPError:
        return None
    return None


def analyze_image_with_backend(
    image_bytes: bytes,
    filename: str,
    mime_type: str = "image/jpeg",
    timeout: float = 45.0,
) -> tuple[ObjectAnalysis, str, bool] | None:
    """Call POST /api/v1/ai/analyze-context and return (ObjectAnalysis, session_id, used_live_ai)."""
    if not _is_backend_configured():
        return None
    try:
        resp = httpx.post(
            f"{BACKEND_URL}/api/v1/ai/analyze-context",
            files={"file": (filename, image_bytes, mime_type)},
            timeout=_client_timeout(timeout),
        )
        if resp.status_code not in (200, 201):
            return None
        body = resp.json()
        used_live_ai = bool(body.get("used_live_ai", False))
        analysis = deserialize_object_analysis(
            body["analysis"],
            is_mock_fallback=not used_live_ai,
        )
        return analysis, str(body["session_id"]), used_live_ai
    except (httpx.HTTPError, KeyError, ValueError):
        return None


def ask_backend_question(
    analysis: ObjectAnalysis,
    selected_comp: ComponentItem | None,
    chat_history: list[dict[str, str]],
    question: str,
    session_id: str | None = None,
    timeout: float = 35.0,
) -> tuple[str, bool, str] | None:
    """Call POST /api/v1/ai/ask and return (answer_markdown, used_live_ai, session_id)."""
    if not _is_backend_configured():
        return None
    payload: dict[str, Any] = {
        "question": question,
        "selected_component_id": selected_comp.id if selected_comp is not None else None,
        "chat_history": chat_history,
    }
    if session_id:
        payload["session_id"] = session_id
    else:
        payload["object_context"] = serialize_object_analysis(analysis)

    try:
        resp = httpx.post(f"{BACKEND_URL}/api/v1/ai/ask", json=payload, timeout=_client_timeout(timeout))
        if resp.status_code == 404 and session_id:
            payload.pop("session_id", None)
            payload["object_context"] = serialize_object_analysis(analysis)
            resp = httpx.post(f"{BACKEND_URL}/api/v1/ai/ask", json=payload, timeout=_client_timeout(timeout))
        if resp.status_code != 200:
            return None
        body = resp.json()
        return (
            str(body["answer"]),
            bool(body.get("used_live_ai", False)),
            str(body["session_id"]),
        )
    except (httpx.HTTPError, KeyError, ValueError):
        return None


def compare_parts_with_backend(
    analysis: ObjectAnalysis,
    left_id: str,
    right_id: str,
    session_id: str | None = None,
    timeout: float = 35.0,
) -> dict[str, Any] | None:
    """Call POST /api/v1/ai/compare and return structured comparison results."""
    if not _is_backend_configured():
        return None
    payload: dict[str, Any] = {
        "left_id": left_id,
        "right_id": right_id,
    }
    if session_id:
        payload["session_id"] = session_id
    else:
        payload["object_context"] = serialize_object_analysis(analysis)

    try:
        resp = httpx.post(f"{BACKEND_URL}/api/v1/ai/compare", json=payload, timeout=_client_timeout(timeout))
        if resp.status_code == 404 and session_id:
            payload.pop("session_id", None)
            payload["object_context"] = serialize_object_analysis(analysis)
            resp = httpx.post(f"{BACKEND_URL}/api/v1/ai/compare", json=payload, timeout=_client_timeout(timeout))
        if resp.status_code != 200:
            return None
        return resp.json()
    except (httpx.HTTPError, ValueError):
        return None


def clear_backend_chat(session_id: str, timeout: float = 5.0) -> bool:
    """Clear backend conversation turns when the user clicks Clear Chat."""
    if not _is_backend_configured():
        return False
    try:
        resp = httpx.post(
            f"{BACKEND_URL}/api/v1/ai/context/{session_id}/clear-chat",
            timeout=_client_timeout(timeout),
        )
        return resp.status_code == 200
    except httpx.HTTPError:
        return False
