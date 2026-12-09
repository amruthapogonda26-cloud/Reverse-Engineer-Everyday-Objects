"""Live Vision LLM reverse-engineering service using the google-genai SDK."""

from __future__ import annotations

import base64
import json
import os
import re
from pathlib import Path
from typing import Any, Literal

from dotenv import load_dotenv
from google import genai
from google.genai import types  # noqa: F401 - exported for SDK byte-part handling
from pydantic import BaseModel, Field, field_validator

from data.mock_objects import ComponentItem, ObjectAnalysis

DEFAULT_VISION_MODEL = "gemini-4-hydrogen"
_ROOT_ENV_PATH = Path(__file__).resolve().parent.parent.parent / ".env"

_VALID_SHAPES = ("box", "cylinder", "sphere", "torus", "cone")
_FALLBACK_PALETTE = [
    "#334155",
    "#0ea5e9",
    "#64748b",
    "#d97706",
    "#10b981",
    "#6366f1",
    "#94a3b8",
    "#f59e0b",
]


class WorkingPrincipleStep(BaseModel):
    """Single sequential step explaining how the uploaded object works."""

    step_number: int = Field(..., ge=1)
    title: str = Field(..., min_length=1)
    explanation: str = Field(..., min_length=1)


class DynamicPartSpec(BaseModel):
    """Component specification with 3D procedural geometry and explode metadata."""

    id: str = Field(..., min_length=1)
    name: str = Field(..., min_length=1)
    visibility: Literal["VISIBLE IN PHOTO", "HIDDEN INSIDE"]
    description: str = Field(..., min_length=1)
    material: str = Field(..., min_length=1)
    function: str = Field(..., min_length=1)
    confidence: float = Field(..., ge=0.0, le=1.0)
    shape: Literal["box", "cylinder", "sphere", "torus", "cone"]
    size: list[float] = Field(..., min_length=3, max_length=3)
    base_position: list[float] = Field(..., min_length=3, max_length=3)
    explode_vector: list[float] = Field(..., min_length=3, max_length=3)
    color: str = Field(..., min_length=4, max_length=9)

    @field_validator("size")
    @classmethod
    def _clamp_size(cls, values: list[float]) -> list[float]:
        return [round(max(0.2, min(3.0, float(v))), 3) for v in values[:3]]

    @field_validator("base_position", "explode_vector")
    @classmethod
    def _round_vec3(cls, values: list[float]) -> list[float]:
        return [round(max(-4.0, min(4.0, float(v))), 3) for v in values[:3]]

    @field_validator("color")
    @classmethod
    def _normalize_hex_color(cls, value: str) -> str:
        cleaned = value.strip()
        if re.fullmatch(r"#[0-9a-fA-F]{6}", cleaned):
            return cleaned.lower()
        if re.fullmatch(r"[0-9a-fA-F]{6}", cleaned):
            return f"#{cleaned.lower()}"
        return "#64748b"


class DynamicObjectAnalysisResult(BaseModel):
    """Strict structured Vision LLM output for any uploaded everyday object."""

    object_name: str = Field(..., min_length=1)
    category: str = Field(..., min_length=1)
    one_line_summary: str = Field(..., min_length=1)
    working_principle_steps: list[WorkingPrincipleStep] = Field(..., min_length=1)
    parts: list[DynamicPartSpec] = Field(..., min_length=6, max_length=10)


def resolve_gemini_api_key() -> str:
    """Resolve GEMINI_API_KEY from environment, project .env, or Streamlit secrets."""
    if _ROOT_ENV_PATH.is_file():
        load_dotenv(_ROOT_ENV_PATH, override=False)

    env_key = (
        os.environ.get("GEMINI_API_KEY")
        or os.environ.get("REOD_GEMINI_API_KEY")
        or ""
    ).strip()
    if env_key:
        return env_key

    try:
        import streamlit as st

        secret_key = str(st.secrets.get("GEMINI_API_KEY", "")).strip()
        if secret_key:
            return secret_key
    except Exception:  # noqa: BLE001 - secrets file may not exist locally
        pass

    raise RuntimeError(
        "GEMINI_API_KEY is missing. Add GEMINI_API_KEY to .env, environment variables, or st.secrets."
    )


def get_vision_model_name() -> str:
    """Return configured Gemini vision model (gemini-4-hydrogen)."""
    configured = (
        os.environ.get("GEMINI_MODEL")
        or os.environ.get("REOD_GEMINI_MODEL")
        or DEFAULT_VISION_MODEL
    ).strip()
    if not configured or configured.startswith(("gemini-2.5", "gemini-2.0", "gemini-1.5")):
        return DEFAULT_VISION_MODEL
    return configured


def analyze_image_with_vision_llm(
    image_bytes: bytes,
    mime_type: str,
    filename: str = "uploaded_object.jpg",
) -> dict[str, Any]:
    """Analyze an uploaded image using google-genai and return structured JSON with 3D parts.

    Raises RuntimeError if the API key is missing or if the Gemini API call fails.
    """
    if not image_bytes:
        raise RuntimeError("Uploaded image is empty.")

    api_key = resolve_gemini_api_key()
    model_name = get_vision_model_name()
    safe_mime = mime_type if mime_type and mime_type.startswith("image/") else "image/jpeg"

    # Build a validated google.genai.types.Part for binary image validation and encode for Interactions API
    _ = types.Part.from_bytes(data=image_bytes, mime_type=safe_mime)
    image_b64 = base64.b64encode(image_bytes).decode("utf-8")

    prompt = (
        "Reverse-engineer the exact everyday object shown in this uploaded photograph. "
        "Do NOT output generic parts or assume a fan/camera unless that exact object is in the photo.\n\n"
        "Return strict JSON matching the schema with:\n"
        "- object_name: specific name of the object shown (e.g., 'Kodak PIXPRO Bridge Camera', "
        "'Espresso Coffee Machine', 'Mechanical Keyboard')\n"
        "- category: engineering/product category\n"
        "- one_line_summary: clear one-sentence explanation of what it does\n"
        "- working_principle_steps: 4 to 6 ordered steps ({step_number, title, explanation})\n"
        "- parts: 6 to 10 real components of THIS specific object, each with:\n"
        "  * id: unique snake_case identifier\n"
        "  * name: clear component name\n"
        "  * visibility: strictly 'VISIBLE IN PHOTO' (outer/observable parts) or 'HIDDEN INSIDE' (internal/enclosed parts)\n"
        "  * description: 1-2 sentence beginner-friendly description\n"
        "  * material: realistic material(s)\n"
        "  * function: primary mechanical, electrical, or structural role\n"
        "  * confidence: float between 0.0 and 1.0\n"
        "  * shape: one of 'box', 'cylinder', 'sphere', 'torus', 'cone'\n"
        "  * size: [width, height, depth] in normalized 3D units (0.2 to 3.0)\n"
        "  * base_position: [x, y, z] assembled coordinates centered around [0, 0, 0] so the parts form "
        "a recognizable 3D layout of this specific object (e.g., cylindrical lens protruding from a "
        "rectangular camera body; flat rectangular chassis with keycap rows for a keyboard; vertical "
        "housing with grouphead/portafilter/drip tray for an espresso machine)\n"
        "  * explode_vector: [dx, dy, dz] outward vector so parts separate cleanly at 100% explode\n"
        "  * color: hex color matching the real part's appearance (e.g., '#1e293b', '#94a3b8')\n"
        f"Uploaded filename: {filename}."
    )

    client = genai.Client(api_key=api_key)
    interaction = client.interactions.create(
        model=model_name,
        system_instruction=(
            "You are an expert mechanical/electrical reverse-engineering educator and 3D CAD "
            "layout designer. Always match the uploaded photograph accurately and produce well-proportioned "
            "3D primitive assemblies centered around [0, 0, 0]."
        ),
        input=[
            {"type": "text", "text": prompt},
            {"type": "image", "data": image_b64, "mime_type": safe_mime},
        ],
        response_format={
            "type": "text",
            "mime_type": "application/json",
            "schema": DynamicObjectAnalysisResult.model_json_schema(),
        },
    )

    output_text = getattr(interaction, "output_text", None)
    if not output_text:
        raise RuntimeError("Gemini Vision returned an empty response.")

    validated = DynamicObjectAnalysisResult.model_validate_json(output_text)
    result = validated.model_dump()
    result["interaction_id"] = getattr(interaction, "id", None)
    result["model_used"] = model_name
    result["is_demo"] = False
    return result


def answer_object_question(
    analysis: dict[str, Any] | ObjectAnalysis,
    selected_component: dict[str, Any] | ComponentItem | None = None,
    chat_history: list[dict[str, str]] | None = None,
    question: str = "",
) -> str:
    """Answer an object-related question grounded strictly in the active analysis_result."""
    api_key = resolve_gemini_api_key()
    model_name = get_vision_model_name()

    if isinstance(analysis, ObjectAnalysis):
        context_dict = demo_to_analysis_result(analysis)
    else:
        context_dict = dict(analysis)

    selected_name = ""
    if isinstance(selected_component, ComponentItem):
        selected_name = selected_component.name
    elif isinstance(selected_component, dict):
        selected_name = str(selected_component.get("name") or "")

    history_lines = "\n".join(
        f"- {msg.get('role', 'user')}: {msg.get('content', '')}"
        for msg in (chat_history or [])[-8:]
    )
    context_json = json.dumps(
        {
            "object_name": context_dict.get("object_name"),
            "category": context_dict.get("category"),
            "one_line_summary": context_dict.get("one_line_summary"),
            "working_principle_steps": context_dict.get("working_principle_steps", []),
            "parts": [
                {
                    "id": p.get("id"),
                    "name": p.get("name"),
                    "visibility": p.get("visibility"),
                    "material": p.get("material"),
                    "function": p.get("function"),
                    "description": p.get("description"),
                    "confidence": p.get("confidence"),
                }
                for p in context_dict.get("parts", [])
            ],
        },
        indent=2,
    )

    prompt = (
        f"Active Object Analysis:\n{context_json}\n\n"
        + (f"Currently Selected Part: {selected_name}\n\n" if selected_name else "")
        + (f"Recent Conversation:\n{history_lines}\n\n" if history_lines else "")
        + f"User Question: {question}\n\n"
        "Answer clearly in beginner-friendly markdown grounded strictly in this analyzed object."
    )

    client = genai.Client(api_key=api_key)
    interaction = client.interactions.create(
        model=model_name,
        system_instruction=(
            "You are a helpful engineering tutor. Answer questions strictly about the active "
            "analyzed object, distinguishing visible parts from hidden inside inferred parts."
        ),
        input=prompt,
    )
    text = getattr(interaction, "output_text", None)
    if not text:
        raise RuntimeError("Gemini returned an empty answer.")
    return str(text)


def demo_to_analysis_result(demo: ObjectAnalysis) -> dict[str, Any]:
    """Convert an explicitly selected demo ObjectAnalysis into the unified analysis_result dict."""
    parts: list[dict[str, Any]] = []
    total = max(1, len(demo.components))

    for idx, comp in enumerate(demo.components):
        shape, size, base_pos, explode_vec, color = _infer_demo_geometry(
            demo.object_id, comp, idx, total
        )
        parts.append(
            {
                "id": comp.id,
                "name": comp.name,
                "visibility": "HIDDEN INSIDE" if comp.visibility == "inferred" else "VISIBLE IN PHOTO",
                "description": comp.plain_english,
                "material": ", ".join(comp.likely_materials) if comp.likely_materials else "Composite",
                "function": comp.purpose,
                "confidence": round(max(0.0, min(1.0, comp.confidence_pct / 100.0)), 2),
                "shape": shape,
                "size": size,
                "base_position": base_pos,
                "explode_vector": explode_vec,
                "color": color,
                "analogy": comp.analogy,
                "working_principle": comp.working_principle,
                "material_notes": comp.material_notes,
                "uncertainty_note": comp.uncertainty_note,
            }
        )

    steps = [
        {
            "step_number": s.step_number,
            "title": s.title,
            "explanation": s.description,
            "analogy": s.analogy,
            "student_takeaway": s.student_takeaway,
            "energy_flow": s.energy_flow,
            "involved_component_ids": list(s.involved_component_ids),
        }
        for s in demo.working_steps
    ]

    return {
        "object_id": demo.object_id,
        "object_name": demo.object_name,
        "category": demo.category,
        "one_line_summary": demo.plain_english_intro or demo.summary,
        "summary": demo.summary,
        "working_principle_steps": steps,
        "parts": parts,
        "starter_questions": list(demo.starter_questions),
        "is_demo": True,
    }


def _infer_demo_geometry(
    object_id: str,
    comp: ComponentItem,
    idx: int,
    total: int,
) -> tuple[str, list[float], list[float], list[float], str]:
    """Generate clean primitive geometry for explicitly chosen Explore demo presets."""
    import math

    text = f"{comp.id} {comp.name}".lower()
    is_visible = comp.visibility == "visible"

    if any(k in text for k in ("lens", "wheel", "gear", "dial", "shutter", "ring", "crown", "blade", "piston")):
        shape = "cylinder"
    elif any(k in text for k in ("cage", "grille", "torus", "bezel", "strap", "band", "seal")):
        shape = "torus"
    elif any(k in text for k in ("ball", "bearing", "sensor", "led", "bulb", "knob")):
        shape = "sphere"
    elif any(k in text for k in ("funnel", "cone", "nozzle", "tip")):
        shape = "cone"
    else:
        shape = "box"

    if shape not in _VALID_SHAPES:
        shape = "box"

    angle = (idx / max(1, total)) * math.pi * 2
    layer_y = ((idx % 3) - 1) * 0.45
    radius = 0.58 if is_visible else 0.25

    if idx == 0 and shape == "box":
        size = [1.5, 0.8, 1.0]
        base_pos = [0.0, 0.0, 0.0]
        explode_vec = [0.0, 0.55, 0.0]
    else:
        size = (
            [0.85, 0.45, 0.85]
            if shape == "cylinder"
            else [0.48, 0.48, 0.48]
            if shape == "sphere"
            else [0.95, 0.45, 0.95]
            if shape == "torus"
            else [0.85, 0.42, 0.68]
        )
        base_pos = [round(math.cos(angle) * radius, 2), round(layer_y, 2), round(math.sin(angle) * radius, 2)]
        explode_vec = [
            round(math.cos(angle) * 1.1, 2),
            round(layer_y * 0.85 + (0.25 if idx % 2 == 0 else -0.25), 2),
            round(math.sin(angle) * 1.1, 2),
        ]

    mats_lower = " ".join(comp.likely_materials).lower()
    if "copper" in mats_lower:
        color = "#d97706"
    elif "glass" in mats_lower or "sapphire" in mats_lower:
        color = "#38bdf8"
    elif "aluminum" in mats_lower or "steel" in mats_lower or "metal" in mats_lower:
        color = "#94a3b8"
    elif "rubber" in mats_lower:
        color = "#1e293b"
    elif "pcb" in mats_lower or "silicon" in mats_lower:
        color = "#10b981"
    else:
        color = _FALLBACK_PALETTE[idx % len(_FALLBACK_PALETTE)]

    return shape, size, base_pos, explode_vec, color
