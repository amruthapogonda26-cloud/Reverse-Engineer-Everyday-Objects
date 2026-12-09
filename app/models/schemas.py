"""Request and response schemas for detection, inspection, and interactive AI."""

import re
from datetime import datetime
from typing import Any, Literal
from pydantic import AliasChoices, BaseModel, Field, model_validator


def _slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "_", value.strip().lower()).strip("_")
    return slug or "component"


class HealthResponse(BaseModel):
    """Service health status response."""

    status: str = "ok"
    app_name: str
    version: str
    detector_backend: str
    live_ai_connected: bool = False
    ai_provider: str = "local-context-fallback"


class BoundingBox(BaseModel):
    """Axis-aligned pixel bounding box."""

    x1: int = Field(..., ge=0, description="Left X coordinate in pixels")
    y1: int = Field(..., ge=0, description="Top Y coordinate in pixels")
    x2: int = Field(..., ge=0, description="Right X coordinate in pixels")
    y2: int = Field(..., ge=0, description="Bottom Y coordinate in pixels")


class Detection(BaseModel):
    """Single detected region or object."""

    label: str
    confidence: float = Field(..., ge=0.0, le=1.0)
    bbox: BoundingBox
    area_ratio: float = Field(..., ge=0.0, le=1.0)


class ImageMetadata(BaseModel):
    """Basic metadata of the analyzed image."""

    filename: str
    width: int = Field(..., gt=0)
    height: int = Field(..., gt=0)
    mode: str
    format: str | None = None


class DetectionResponse(BaseModel):
    """Response returned by the object detection endpoint."""

    backend: str
    confidence_threshold: float
    image: ImageMetadata
    count: int
    detections: list[Detection]


class ModelInspectionResult(BaseModel):
    """Safe static inspection summary for an uploaded model artifact."""

    filename: str
    size_bytes: int = Field(..., ge=0)
    sha256: str
    detected_format: str
    details: dict[str, Any] = Field(default_factory=dict)


class SupportedFormatsResponse(BaseModel):
    """Supported image and model artifact formats."""

    image_formats: list[str]
    model_formats: list[str]


class ComponentInfo(BaseModel):
    """Detailed component breakdown aligned with both Phase 6 AI and frontend ComponentItem."""

    id: str = Field(default="", description="Stable component identifier")
    name: str = Field(..., min_length=1, description="Component name")
    icon: str = Field(default=":material/settings:", description="Material icon token")
    short_tag: str = Field(default="Core Part", description="Short 2-3 word label")
    visibility: Literal["visible", "inferred"] = Field(
        default="visible", description="Whether visible in photo or inferred inside"
    )
    confidence: Literal["High", "Medium", "Low"] = Field(
        default="High", description="Confidence tier"
    )
    confidence_pct: int = Field(default=85, ge=0, le=100, description="Confidence percentage")
    difficulty: Literal["Beginner", "Intermediate", "Advanced"] = Field(
        default="Beginner", description="Concept difficulty level"
    )
    plain_english: str = Field(default="", description="Plain-English one-liner")
    analogy: str = Field(default="", description="Relatable everyday analogy")
    purpose: str = Field(default="", description="Primary role of the component")
    function: str = Field(default="", description="Primary role alias")
    working_principle: str = Field(
        ..., min_length=1, description="How the component operates physically or logically"
    )
    likely_materials: list[str] = Field(
        default_factory=list, description="List of likely materials"
    )
    material: str = Field(default="", description="Comma-separated material summary")
    material_notes: str = Field(default="", description="Why this material is used")
    uncertainty_note: str = Field(
        default="", description="Visibility/estimation note shown in the inspector"
    )
    model_node_ref: str | None = Field(
        default=None, description="Optional 3D mesh group reference"
    )
    shape: Literal["box", "cylinder", "sphere", "torus", "cone"] = Field(
        default="box", description="3D primitive geometry for procedural assembly"
    )
    size: list[float] = Field(
        default_factory=lambda: [1.0, 0.5, 1.0],
        description="[width, height, depth] in normalized 3D units (0.2 to 3.0)",
    )
    base_position: list[float] = Field(
        default_factory=lambda: [0.0, 0.0, 0.0],
        description="[x, y, z] assembled coordinates centered around [0, 0, 0]",
    )
    explode_vector: list[float] = Field(
        default_factory=lambda: [0.0, 0.8, 0.0],
        description="[dx, dy, dz] outward offset vector at 100% explode",
    )
    color: str = Field(
        default="#64748b",
        description="Hex color string matching the component's real-world appearance",
    )

    @model_validator(mode="before")
    @classmethod
    def _normalize_component_fields(cls, raw: Any) -> Any:
        if not isinstance(raw, dict):
            return raw
        data = dict(raw)
        name = str(data.get("name") or "").strip()
        if not data.get("id") and name:
            data["id"] = _slugify(name)

        purpose = str(data.get("purpose") or data.get("function") or "").strip()
        if not purpose:
            raise ValueError("Component must provide 'purpose' or 'function'.")
        data["purpose"] = purpose
        data["function"] = str(data.get("function") or purpose).strip()

        raw_materials = data.get("likely_materials")
        raw_material_str = str(data.get("material") or "").strip()
        if isinstance(raw_materials, list) and raw_materials:
            materials_list = [str(m).strip() for m in raw_materials if str(m).strip()]
        elif raw_material_str:
            materials_list = [m.strip() for m in raw_material_str.split(",") if m.strip()]
        else:
            raise ValueError("Component must provide 'likely_materials' or 'material'.")
        data["likely_materials"] = materials_list
        data["material"] = raw_material_str or ", ".join(materials_list)

        if not str(data.get("plain_english") or "").strip():
            data["plain_english"] = purpose
        if not str(data.get("analogy") or "").strip():
            data["analogy"] = f"Works like a dedicated part handling: {purpose.rstrip('.').lower()}."
        if not str(data.get("material_notes") or "").strip():
            data["material_notes"] = f"Typically made from {data['material']}."
        if not str(data.get("uncertainty_note") or "").strip():
            vis = data.get("visibility", "visible")
            data["uncertainty_note"] = (
                "Directly visible in the reference photo."
                if vis == "visible"
                else "Hidden inside the assembly and inferred from standard design."
            )
        return data


class WorkingStepInfo(BaseModel):
    """Sequential working-principle step aligned with frontend WorkingStep."""

    step_number: int = Field(..., ge=1)
    title: str = Field(..., min_length=1)
    description: str = Field(..., min_length=1)
    analogy: str = Field(default="")
    student_takeaway: str = Field(default="")
    energy_flow: str = Field(default="")
    involved_component_ids: list[str] = Field(default_factory=list)


class ModelAssetInfo(BaseModel):
    """3D model viewer metadata aligned with frontend ModelAssetConfig."""

    source_type: Literal["demo_placeholder", "matched_library", "ai_generated"] = "demo_placeholder"
    asset_path: str = ""
    label: str = "Interactive 3D Reference Assembly"
    note: str = (
        "Illustrative 3D reference model for inspecting structure; not an exact scan of the photo."
    )
    is_exact_reconstruction: bool = False
    supports_node_selection: bool = True


class ObjectAnalysisSummary(BaseModel):
    """Structured reverse-engineering breakdown aligned with frontend ObjectAnalysis."""

    object_id: str = Field(default="", description="Object identifier")
    object_name: str = Field(..., min_length=1, description="Identified everyday object name")
    category: str = Field(default="Everyday Object", description="Object category")
    difficulty_level: Literal["Beginner", "Intermediate", "Advanced"] = "Beginner"
    summary: str = Field(default="", description="Detailed object summary")
    overview: str = Field(default="", description="Short beginner-friendly overview")
    plain_english_intro: str = Field(default="", description="One-sentence plain-English intro")
    identification_confidence: Literal["High", "Medium", "Low"] = "High"
    identification_confidence_pct: int = Field(default=90, ge=0, le=100)
    reference_image_path: str = Field(default="")
    model_asset: ModelAssetInfo | None = None
    components: list[ComponentInfo] = Field(
        default_factory=list, description="Identified components of the object"
    )
    working_steps: list[WorkingStepInfo] = Field(
        default_factory=list, description="Step-by-step working principles"
    )
    overall_working_principle: str = Field(
        default="", description="How all components work together"
    )
    starter_questions: list[str] = Field(
        default_factory=list, description="One-click starter questions for Ask AI"
    )
    safety_or_care_notes: list[str] = Field(
        default_factory=list, description="Optional safety or maintenance notes"
    )
    is_mock_for_upload: bool = False

    @model_validator(mode="before")
    @classmethod
    def _normalize_object_fields(cls, raw: Any) -> Any:
        if not isinstance(raw, dict):
            return raw
        data = dict(raw)
        obj_name = str(data.get("object_name") or "").strip()
        if not data.get("object_id") and obj_name:
            data["object_id"] = _slugify(obj_name)

        summary = str(
            data.get("summary")
            or data.get("overview")
            or data.get("plain_english_intro")
            or ""
        ).strip()
        if not summary and obj_name:
            summary = f"Reverse-engineered breakdown of {obj_name}."
        data["summary"] = summary
        data["overview"] = str(data.get("overview") or summary).strip()
        data["plain_english_intro"] = str(
            data.get("plain_english_intro") or data["overview"]
        ).strip()

        steps = data.get("working_steps") or []
        overall = str(data.get("overall_working_principle") or "").strip()
        if not overall:
            if isinstance(steps, list) and steps:
                step_titles = [
                    str(s.get("title") or s.get("description") or "").strip()
                    for s in steps
                    if isinstance(s, dict)
                ]
                overall = " -> ".join(t for t in step_titles if t) or summary
            else:
                overall = summary
        data["overall_working_principle"] = overall
        return data


class ConversationTurn(BaseModel):
    """Single interactive turn stored in an analysis session."""

    turn_type: Literal["analysis", "question", "comparison"]
    user_input: str
    assistant_response: str
    referenced_components: list[str] = Field(default_factory=list)
    interaction_id: str | None = None
    created_at: datetime


class AnalysisContextResponse(BaseModel):
    """Stored analysis context and conversation history for a session."""

    session_id: str
    provider: str
    used_live_ai: bool = False
    analysis: ObjectAnalysisSummary
    last_interaction_id: str | None = None
    turn_count: int = Field(..., ge=0)
    history: list[ConversationTurn] = Field(default_factory=list)


class AIStatusResponse(BaseModel):
    """Status endpoint indicating whether live Gemini AI is connected."""

    live_ai_connected: bool
    provider: str
    model: str
    active_sessions: int = Field(..., ge=0)


class ClearChatResponse(BaseModel):
    """Response returned after clearing chat turns for an analysis session."""

    session_id: str
    cleared: bool = True
    turn_count: int = Field(..., ge=0)


class ChatMessageInput(BaseModel):
    """Single chat message passed from the frontend chat history."""

    role: Literal["user", "assistant"]
    content: str


class AskAIRequest(BaseModel):
    """Request payload for asking an object-related follow-up question."""

    question: str = Field(..., min_length=1, max_length=2000)
    session_id: str | None = Field(
        default=None, description="Existing session ID to maintain conversation context"
    )
    object_context: ObjectAnalysisSummary | None = Field(
        default=None,
        description="Optional inline object analysis used when starting a new session",
    )
    selected_component_id: str | None = Field(
        default=None,
        description="Component ID currently selected in the frontend Parts inspector",
    )
    chat_history: list[ChatMessageInput] = Field(
        default_factory=list,
        description="Optional prior chat messages from the frontend session",
    )


class AskAIAnswerPayload(BaseModel):
    """Structured AI answer payload returned for a question."""

    answer: str = Field(..., description="Clear answer grounded in the analyzed object")
    referenced_components: list[str] = Field(
        default_factory=list, description="Names of components referenced in the answer"
    )
    follow_up_suggestions: list[str] = Field(
        default_factory=list, description="Suggested follow-up questions for the user"
    )


class AskAIResponse(BaseModel):
    """API response returned by the Ask AI endpoint."""

    session_id: str
    provider: str
    used_live_ai: bool = False
    object_name: str
    question: str
    answer: str
    reply_markdown: str = ""
    referenced_components: list[str] = Field(default_factory=list)
    follow_up_suggestions: list[str] = Field(default_factory=list)
    interaction_id: str | None = None
    turn_count: int = Field(..., ge=1)


class ComponentAttributeDiff(BaseModel):
    """Attribute-level comparison between two components."""

    aspect: str = Field(..., description="Comparison dimension (e.g., Function, Material)")
    component_a_detail: str
    component_b_detail: str
    comparison_note: str = Field(..., description="Summary of how the two compare on this aspect")


class ComparisonTableRow(BaseModel):
    """Side-by-side table row matching the frontend Compare Two Parts table."""

    property: str
    component_a_value: str
    component_b_value: str


class CompareComponentsRequest(BaseModel):
    """Request payload for comparing two components of an analyzed object."""

    component_a: str = Field(
        ...,
        min_length=1,
        validation_alias=AliasChoices("component_a", "left_id"),
        description="First component name or ID",
    )
    component_b: str = Field(
        ...,
        min_length=1,
        validation_alias=AliasChoices("component_b", "right_id"),
        description="Second component name or ID",
    )
    session_id: str | None = Field(
        default=None, description="Existing session ID containing object analysis context"
    )
    object_context: ObjectAnalysisSummary | None = Field(
        default=None,
        description="Optional inline object analysis used when starting a new session",
    )
    criteria: list[str] = Field(
        default_factory=lambda: ["function", "material", "working_principle"],
        description="Comparison criteria to evaluate",
    )


class ComponentComparisonPayload(BaseModel):
    """Structured comparison output produced by the AI or local comparison engine."""

    similarities: list[str] = Field(default_factory=list)
    differences: list[ComponentAttributeDiff] = Field(default_factory=list)
    functional_relationship: str = Field(
        ..., description="How the two components interact inside the object"
    )
    summary: str = Field(..., description="Beginner-friendly comparison takeaway")


class ComponentComparisonResponse(BaseModel):
    """API response returned by the component comparison endpoint."""

    session_id: str
    provider: str
    used_live_ai: bool = False
    object_name: str
    component_a_id: str = ""
    component_b_id: str = ""
    component_a: str
    component_b: str
    criteria: list[str]
    main_difference: str = ""
    comparison_rows: list[ComparisonTableRow] = Field(default_factory=list)
    similarities: list[str] = Field(default_factory=list)
    differences: list[ComponentAttributeDiff] = Field(default_factory=list)
    functional_relationship: str
    summary: str
    interaction_id: str | None = None
    turn_count: int = Field(..., ge=1)
