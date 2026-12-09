"""Interactive AI Q&A, component comparison, and context management services."""

from __future__ import annotations

import base64
import os
import re
import threading
import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import TypeVar

from pydantic import BaseModel

from app.config import settings
from app.models.schemas import (
    AIStatusResponse,
    AnalysisContextResponse,
    AskAIAnswerPayload,
    AskAIResponse,
    ChatMessageInput,
    ClearChatResponse,
    ComparisonTableRow,
    ComponentAttributeDiff,
    ComponentComparisonPayload,
    ComponentComparisonResponse,
    ComponentInfo,
    ConversationTurn,
    ModelAssetInfo,
    ObjectAnalysisSummary,
    WorkingStepInfo,
)
from app.services.detector import HeuristicRegionDetector, decode_image

ModelT = TypeVar("ModelT", bound=BaseModel)

_STOPWORDS = frozenset(
    {
        "the",
        "and",
        "for",
        "with",
        "that",
        "this",
        "from",
        "into",
        "used",
        "uses",
        "using",
        "which",
        "when",
        "where",
        "what",
        "how",
        "why",
        "are",
        "was",
        "were",
        "been",
        "being",
        "have",
        "has",
        "had",
        "does",
        "made",
        "also",
        "over",
        "under",
        "through",
        "between",
    }
)


class ContextNotFoundError(KeyError):
    """Raised when a requested analysis session ID does not exist."""


class ComponentNotFoundError(ValueError):
    """Raised when a requested component cannot be matched in the object context."""


class AIProviderError(RuntimeError):
    """Raised when the configured AI provider fails to produce a valid response."""


@dataclass
class AnalysisSession:
    """Mutable session state holding an object analysis and conversation history."""

    session_id: str
    provider: str
    used_live_ai: bool
    analysis: ObjectAnalysisSummary
    initial_interaction_id: str | None = None
    last_interaction_id: str | None = None
    history: list[ConversationTurn] = field(default_factory=list)

    def to_response(self) -> AnalysisContextResponse:
        """Convert internal session state to the public API schema."""
        return AnalysisContextResponse(
            session_id=self.session_id,
            provider=self.provider,
            used_live_ai=self.used_live_ai,
            analysis=self.analysis,
            last_interaction_id=self.last_interaction_id,
            turn_count=len(self.history),
            history=list(self.history),
        )


class AnalysisContextStore:
    """Thread-safe session store backed by PostgreSQL with an in-memory cache."""

    def __init__(self, *, persist_to_db: bool = True, load_from_db: bool = True) -> None:
        self._lock = threading.RLock()
        self._sessions: dict[str, AnalysisSession] = {}
        self._db_ids: dict[str, int] = {}
        self._raw_bundles: dict[str, dict] = {}
        self._persist_to_db = persist_to_db
        if load_from_db:
            self._hydrate_from_db()

    def _hydrate_from_db(self) -> None:
        """Load persisted analysis sessions from PostgreSQL if available."""
        try:
            from database.ai_persistence import load_all_persisted_sessions

            rows = load_all_persisted_sessions()
        except Exception:  # noqa: BLE001 - allow offline/unconfigured DB tests to run
            return

        with self._lock:
            for item in reversed(rows):
                sid = str(item["session_id"])
                if sid in self._sessions:
                    continue
                self._sessions[sid] = AnalysisSession(
                    session_id=sid,
                    provider=str(item["provider"]),
                    used_live_ai=bool(item["used_live_ai"]),
                    analysis=item["analysis"],
                    initial_interaction_id=item["initial_interaction_id"],
                    last_interaction_id=item["last_interaction_id"],
                    history=list(item["history"]),
                )
                if item.get("db_id") is not None:
                    self._db_ids[sid] = int(item["db_id"])
                if isinstance(item.get("raw_bundle"), dict):
                    self._raw_bundles[sid] = dict(item["raw_bundle"])

    def create(
        self,
        analysis: ObjectAnalysisSummary,
        provider: str,
        used_live_ai: bool = False,
        interaction_id: str | None = None,
        initial_note: str | None = None,
    ) -> AnalysisSession:
        """Create and store a new analysis session."""
        session_id = uuid.uuid4().hex
        note = initial_note or f"Analyze {analysis.object_name}"
        initial_turn = ConversationTurn(
            turn_type="analysis",
            user_input=note,
            assistant_response=analysis.overview,
            referenced_components=[c.name for c in analysis.components],
            interaction_id=interaction_id,
            created_at=_utc_now(),
        )
        session = AnalysisSession(
            session_id=session_id,
            provider=provider,
            used_live_ai=used_live_ai,
            analysis=analysis,
            initial_interaction_id=interaction_id,
            last_interaction_id=interaction_id,
            history=[initial_turn],
        )
        db_id: int | None = None
        if self._persist_to_db:
            try:
                from database.ai_persistence import persist_analysis_session

                db_id = persist_analysis_session(
                    session_id=session_id,
                    analysis=analysis,
                    provider=provider,
                    used_live_ai=used_live_ai,
                    interaction_id=interaction_id,
                    initial_note=note,
                )
            except Exception:  # noqa: BLE001 - keep in-memory session working if DB is off
                db_id = None

        with self._lock:
            self._sessions[session_id] = session
            if db_id is not None:
                self._db_ids[session_id] = db_id
                self._raw_bundles[session_id] = {
                    "session_id": session_id,
                    "provider": provider,
                    "used_live_ai": used_live_ai,
                    "initial_interaction_id": interaction_id,
                    "last_interaction_id": interaction_id,
                    "initial_note": note,
                    "analysis": analysis.model_dump(),
                }
        return session

    def get(self, session_id: str) -> AnalysisSession:
        """Retrieve an existing analysis session or raise ContextNotFoundError."""
        with self._lock:
            session = self._sessions.get(session_id)
        if session is None and self._persist_to_db:
            self._hydrate_from_db()
            with self._lock:
                session = self._sessions.get(session_id)
        if session is None:
            raise ContextNotFoundError(f"Unknown analysis session_id: '{session_id}'")
        return session

    def list_all(self) -> list[AnalysisSession]:
        """Return all stored analysis sessions in insertion order."""
        with self._lock:
            return list(self._sessions.values())

    def count(self) -> int:
        """Return number of active analysis sessions."""
        with self._lock:
            return len(self._sessions)

    def append_turn(
        self,
        session_id: str,
        turn: ConversationTurn,
        interaction_id: str | None = None,
    ) -> AnalysisSession:
        """Append a conversation turn to an existing analysis session."""
        with self._lock:
            session = self.get(session_id)
            session.history.append(turn)
            if interaction_id:
                session.last_interaction_id = interaction_id
            db_id = self._db_ids.get(session_id)
            bundle = self._raw_bundles.get(session_id)

        if self._persist_to_db and db_id is not None:
            try:
                from database.ai_persistence import append_session_turn

                append_session_turn(
                    db_analysis_id=db_id,
                    session_id=session_id,
                    turn=turn,
                    last_interaction_id=session.last_interaction_id,
                    raw_bundle=bundle,
                )
            except Exception:  # noqa: BLE001 - keep in-memory state intact if DB write fails
                pass
        return session

    def clear_chat(self, session_id: str) -> AnalysisSession:
        """Clear Q&A and comparison turns while preserving the initial object analysis."""
        with self._lock:
            session = self.get(session_id)
            session.history = session.history[:1]
            session.last_interaction_id = session.initial_interaction_id
            return session

    def clear(self) -> None:
        """Remove all stored sessions (primarily for test isolation)."""
        with self._lock:
            self._sessions.clear()
            self._db_ids.clear()
            self._raw_bundles.clear()

class BaseInteractiveAIProvider(ABC):
    """Abstract provider interface for Phase 6 interactive AI operations."""

    name: str
    is_live: bool = False

    @abstractmethod
    def analyze_image(
        self,
        image_bytes: bytes,
        mime_type: str,
        filename: str,
        object_hint: str | None = None,
    ) -> tuple[ObjectAnalysisSummary, str | None]:
        """Reverse-engineer an object image into components, materials, and principles."""

    @abstractmethod
    def answer_question(
        self,
        session: AnalysisSession,
        question: str,
        selected_component: ComponentInfo | None = None,
        chat_history: list[ChatMessageInput] | None = None,
    ) -> tuple[AskAIAnswerPayload, str | None]:
        """Answer an object-related question using the stored analysis context."""

    @abstractmethod
    def compare_components(
        self,
        session: AnalysisSession,
        component_a: ComponentInfo,
        component_b: ComponentInfo,
        criteria: list[str],
    ) -> tuple[ComponentComparisonPayload, str | None]:
        """Compare two components within the analyzed object context."""


class GeminiInteractiveAIProvider(BaseInteractiveAIProvider):
    """Google Gemini Interactions API provider using the google-genai SDK."""

    is_live = True

    def __init__(self, api_key: str, model: str = "gemini-4-hydrogen") -> None:
        from google import genai

        self._client = genai.Client(api_key=api_key)
        self.name = model
        self._model = model

    def analyze_image(
        self,
        image_bytes: bytes,
        mime_type: str,
        filename: str,
        object_hint: str | None = None,
    ) -> tuple[ObjectAnalysisSummary, str | None]:
        image_b64 = base64.b64encode(image_bytes).decode("utf-8")
        hint_line = f" User hint: {object_hint}." if object_hint else ""
        prompt = (
            "Reverse-engineer the everyday object shown in this image for an interactive 3D student explorer. "
            "Identify 6 to 10 real components specific to the exact object in the photograph—never return "
            "generic placeholder parts. Provide object_name, category, difficulty_level, summary, "
            "plain_english_intro, identification_confidence ('High', 'Medium', or 'Low'), "
            "identification_confidence_pct, components (each with snake_case id, name, short_tag, "
            "visibility 'visible' or 'inferred', confidence, confidence_pct, plain_english, analogy, "
            "purpose, working_principle, likely_materials, material_notes, uncertainty_note, AND 3D "
            "geometry fields: shape ('box'|'cylinder'|'sphere'|'torus'|'cone'), size ([w,h,d] in 0.2..3.0), "
            "base_position ([x,y,z] centered around [0,0,0] forming a recognizable 3D layout of this specific "
            "object), explode_vector ([dx,dy,dz] outward direction when exploding), and color (hex string "
            "matching the real part)), working_steps (step_number, title, description, analogy, "
            "student_takeaway, energy_flow, involved_component_ids), overall_working_principle, "
            "starter_questions, and safety_or_care_notes. "
            "Strictly distinguish directly visible parts from inferred internal parts."
            f"{hint_line} Image filename: {filename}."
        )
        return self._create_structured_interaction(
            system_instruction=(
                "You are an engineering educator who reverse-engineers everyday objects "
                "into accurate, beginner-friendly component breakdowns with clear visible vs. "
                "inferred epistemic honesty."
            ),
            input_payload=[
                {"type": "text", "text": prompt},
                {"type": "image", "data": image_b64, "mime_type": mime_type},
            ],
            schema_model=ObjectAnalysisSummary,
        )

    def answer_question(
        self,
        session: AnalysisSession,
        question: str,
        selected_component: ComponentInfo | None = None,
        chat_history: list[ChatMessageInput] | None = None,
    ) -> tuple[AskAIAnswerPayload, str | None]:
        context_block = _format_context_prompt(
            session=session,
            selected_component=selected_component,
            external_history=chat_history,
        )
        prompt = (
            f"{context_block}\n\n"
            f"User question: {question}\n\n"
            "Answer clearly in beginner-friendly markdown grounded in the object's components, "
            "materials, and working principles. Also list referenced component names and 2-3 "
            "helpful follow-up questions."
        )
        return self._create_structured_interaction(
            system_instruction=(
                "You are an interactive reverse-engineering assistant. Stay grounded in the "
                "provided object analysis and conversation history, and keep explanations clear."
            ),
            input_payload=prompt,
            schema_model=AskAIAnswerPayload,
            previous_interaction_id=session.last_interaction_id,
        )

    def compare_components(
        self,
        session: AnalysisSession,
        component_a: ComponentInfo,
        component_b: ComponentInfo,
        criteria: list[str],
    ) -> tuple[ComponentComparisonPayload, str | None]:
        context_block = _format_context_prompt(session=session)
        criteria_text = ", ".join(criteria)
        prompt = (
            f"{context_block}\n\n"
            f"Compare these two components of '{session.analysis.object_name}':\n"
            f"1) {component_a.name} ({component_a.visibility}, {component_a.confidence_pct}% confidence): "
            f"purpose={component_a.purpose}; material={component_a.material}; "
            f"working_principle={component_a.working_principle}\n"
            f"2) {component_b.name} ({component_b.visibility}, {component_b.confidence_pct}% confidence): "
            f"purpose={component_b.purpose}; material={component_b.material}; "
            f"working_principle={component_b.working_principle}\n\n"
            f"Evaluate these criteria: {criteria_text}.\n"
            "Return similarities, aspect-by-aspect differences, how the two components work "
            "together (functional_relationship), and a concise summary."
        )
        return self._create_structured_interaction(
            system_instruction=(
                "You are an engineering educator comparing components of an everyday object. "
                "Be accurate, structured, and easy for beginners to understand."
            ),
            input_payload=prompt,
            schema_model=ComponentComparisonPayload,
            previous_interaction_id=session.last_interaction_id,
        )

    def _create_structured_interaction(
        self,
        system_instruction: str,
        input_payload: str | list[dict[str, str]],
        schema_model: type[ModelT],
        previous_interaction_id: str | None = None,
    ) -> tuple[ModelT, str | None]:
        kwargs: dict[str, object] = {
            "model": self._model,
            "system_instruction": system_instruction,
            "input": input_payload,
            "response_format": {
                "type": "text",
                "mime_type": "application/json",
                "schema": schema_model.model_json_schema(),
            },
        }
        if previous_interaction_id:
            kwargs["previous_interaction_id"] = previous_interaction_id

        try:
            interaction = self._client.interactions.create(**kwargs)
            output_text = getattr(interaction, "output_text", None)
            if not output_text:
                raise AIProviderError("Gemini returned an empty response.")
            parsed = schema_model.model_validate_json(output_text)
            return parsed, getattr(interaction, "id", None)
        except AIProviderError:
            raise
        except Exception as exc:  # noqa: BLE001 - wrap SDK/network/validation errors cleanly
            raise AIProviderError(f"Gemini interaction failed: {exc}") from exc


class LocalInteractiveAIProvider(BaseInteractiveAIProvider):
    """Deterministic context-grounded fallback when no Gemini API key is configured."""

    name = "local-context-fallback"
    is_live = False

    def __init__(self) -> None:
        self._region_detector = HeuristicRegionDetector()

    def analyze_image(
        self,
        image_bytes: bytes,
        mime_type: str,
        filename: str,
        object_hint: str | None = None,
    ) -> tuple[ObjectAnalysisSummary, str | None]:
        image = decode_image(image_bytes)
        detection = self._region_detector.detect(
            image=image, filename=filename, confidence_threshold=0.25
        )
        object_name = (
            object_hint.strip()
            if object_hint and object_hint.strip()
            else _name_from_filename(filename)
        )
        region_count = max(1, detection.count)
        components = [
            ComponentInfo(
                id=f"detected_region_{idx + 1}",
                name=f"Detected Region {idx + 1}",
                icon=":material/visibility:",
                short_tag="Visible Region",
                visibility="visible",
                confidence="Medium",
                confidence_pct=max(50, min(95, int(round(det.confidence * 100)))),
                difficulty="Beginner",
                plain_english="Primary structural or interactive surface identified visually.",
                analogy="Like the outer shell or visible panel of an everyday gadget.",
                purpose="Primary structural or interactive surface identified visually.",
                working_principle=(
                    f"Occupying bounding box ({det.bbox.x1}, {det.bbox.y1}) to "
                    f"({det.bbox.x2}, {det.bbox.y2}) in {detection.image.width}x{detection.image.height} image."
                ),
                likely_materials=["Requires Gemini API key for visual material classification"],
                material_notes="Connect GEMINI_API_KEY in .env for material classification.",
                uncertainty_note="Detected visually in fallback mode without live Vision LLM.",
            )
            for idx, det in enumerate(detection.detections[:5])
        ]
        if not components:
            components = [
                ComponentInfo(
                    id="main_body",
                    name="Main Body",
                    icon=":material/category:",
                    short_tag="Main Frame",
                    visibility="visible",
                    confidence="Medium",
                    confidence_pct=70,
                    difficulty="Beginner",
                    plain_english="Primary housing and structural frame of the object.",
                    analogy="Like the sturdy outer shell holding everything together.",
                    purpose="Primary housing and structural frame of the object.",
                    working_principle="Provides physical support and houses internal parts.",
                    likely_materials=["Requires Gemini API key for material identification"],
                    material_notes="Connect GEMINI_API_KEY in .env for material classification.",
                    uncertainty_note="Fallback component created without live Vision LLM.",
                )
            ]

        working_steps = [
            WorkingStepInfo(
                step_number=1,
                title="Visual Structure Identified",
                description=(
                    f"Detected {region_count} foreground region(s) in {filename} ({mime_type})."
                ),
                analogy="Like spotting the main outer pieces of a device before opening it.",
                student_takeaway="Outer regions form the visible boundary and user interface.",
                energy_flow="Visual Capture -> Region Breakdown",
                involved_component_ids=[c.id for c in components],
            )
        ]

        analysis = ObjectAnalysisSummary(
            object_name=object_name,
            category="Everyday Object • Local Fallback",
            summary=(
                f"Local fallback analysis for '{object_name}' ({region_count} visual region(s) "
                f"detected in {mime_type}). Set GEMINI_API_KEY for full AI reverse engineering."
            ),
            plain_english_intro=(
                f"Local fallback preview for {object_name}. Connect GEMINI_API_KEY for full component identification."
            ),
            identification_confidence="Medium",
            identification_confidence_pct=70,
            model_asset=ModelAssetInfo(
                source_type="demo_placeholder",
                label=f"{object_name} Reference Assembly",
            ),
            components=components,
            working_steps=working_steps,
            overall_working_principle=(
                f"'{object_name}' coordinates its {len(components)} identified part(s) as a single "
                "mechanical/functional assembly."
            ),
            starter_questions=[
                f"Explain how {object_name} works like I'm 12",
                f"What happens if {components[0].name} breaks?",
                f"What materials is {object_name} made of?",
            ],
            safety_or_care_notes=[
                "Set GEMINI_API_KEY in .env to enable full Gemini Vision component identification."
            ],
            is_mock_for_upload=True,
        )
        return analysis, None

    def answer_question(
        self,
        session: AnalysisSession,
        question: str,
        selected_component: ComponentInfo | None = None,
        chat_history: list[ChatMessageInput] | None = None,
    ) -> tuple[AskAIAnswerPayload, str | None]:
        analysis = session.analysis
        q_lower = question.lower().strip()

        if any(phrase in q_lower for phrase in ("like i'm 12", "like im 12", "simple", "eli5", "beginner")):
            if analysis.working_steps:
                steps_plain = "\n".join(
                    f"{s.step_number}. **{s.title}** — {s.student_takeaway or s.description}"
                    + (f" *({s.analogy})*" if s.analogy else "")
                    for s in analysis.working_steps
                )
                answer = (
                    f"Imagine **{analysis.object_name}** as a team of simple parts working in a chain:\n\n"
                    f"{analysis.plain_english_intro}\n\n{steps_plain}"
                )
            else:
                answer = (
                    f"In simple terms, **{analysis.object_name}** works like this: "
                    f"{analysis.overall_working_principle}"
                )
            referenced = [c.name for c in analysis.components[:3]]
            return (
                AskAIAnswerPayload(
                    answer=answer,
                    referenced_components=referenced,
                    follow_up_suggestions=_generate_follow_ups(analysis, referenced, selected_component),
                ),
                None,
            )

        if any(word in q_lower for word in ("break", "fails", "fail", "damaged", "missing", "stops working")):
            matched_fail = _match_components_in_text(analysis.components, q_lower)
            target = matched_fail[0] if matched_fail else (
                selected_component
                or (_last_referenced_components(session)[0] if _last_referenced_components(session) else None)
                or (analysis.components[0] if analysis.components else None)
            )
            if target is not None:
                impacted_steps = [
                    f"Step {s.step_number} ({s.title})"
                    for s in analysis.working_steps
                    if target.id in s.involved_component_ids
                ]
                step_text = (
                    f"That directly interrupts **{', '.join(impacted_steps)}**."
                    if impacted_steps
                    else "The overall balance, safety, or operation of the object would suffer."
                )
                answer = (
                    f"If **{target.name}** breaks or stops working:\n\n"
                    f"- **What stops happening:** It can no longer perform its main job — *{target.purpose}*\n"
                    f"- **System effect:** {step_text}\n"
                    f"- **Why it matters:** {target.analogy}"
                )
                return (
                    AskAIAnswerPayload(
                        answer=answer,
                        referenced_components=[target.name],
                        follow_up_suggestions=_generate_follow_ups(analysis, [target.name], target),
                    ),
                    None,
                )

        matched = _match_components_in_text(analysis.components, q_lower)
        if not matched and _contains_pronoun_reference(q_lower):
            matched = _last_referenced_components(session)
            if not matched and selected_component is not None:
                matched = [selected_component]
        if not matched and selected_component is not None and any(
            k in q_lower for k in ("selected", "this part", "this component")
        ):
            matched = [selected_component]

        if matched:
            answer = _build_component_answer(analysis, matched, q_lower)
            referenced = [c.name for c in matched]
        elif any(k in q_lower for k in ("hidden", "inferred", "inside", "guessed")):
            inferred = [c for c in analysis.components if c.visibility == "inferred"]
            if inferred:
                items = "; ".join(f"{c.name} ({c.uncertainty_note})" for c in inferred)
                answer = f"Hidden/inferred internal parts of {analysis.object_name}: {items}"
                referenced = [c.name for c in inferred]
            else:
                answer = f"All currently listed parts of {analysis.object_name} are visible in the photo."
                referenced = []
        elif any(k in q_lower for k in ("component", "part", "parts", "list", "made of")):
            parts_summary = "; ".join(
                f"{c.name} ({c.material} — {c.purpose})" for c in analysis.components
            )
            answer = (
                f"{analysis.object_name} consists of {len(analysis.components)} main components: "
                f"{parts_summary}."
            )
            referenced = [c.name for c in analysis.components]
        elif any(k in q_lower for k in ("work", "principle", "operate", "how does", "function")):
            answer = (
                f"How {analysis.object_name} works: {analysis.overall_working_principle} "
                f"Key parts involved: {', '.join(c.name for c in analysis.components)}."
            )
            referenced = [c.name for c in analysis.components]
        elif any(k in q_lower for k in ("material", "made", "plastic", "metal", "steel")):
            materials = "; ".join(f"{c.name}: {c.material}" for c in analysis.components)
            answer = f"Materials used in {analysis.object_name}: {materials}."
            referenced = [c.name for c in analysis.components]
        elif any(k in q_lower for k in ("safe", "care", "maintain", "clean", "hazard", "danger")):
            notes = (
                " ".join(analysis.safety_or_care_notes)
                if analysis.safety_or_care_notes
                else "Inspect moving or electrical parts before disassembly and follow manufacturer guidelines."
            )
            answer = f"Safety and care for {analysis.object_name}: {notes}"
            referenced = []
        else:
            prior_count = max(len(session.history) - 1, len(chat_history or []))
            prior_context = (
                f"Building on our earlier discussion ({prior_count} prior turn(s)), "
                if prior_count > 0
                else ""
            )
            answer = (
                f"{prior_context}{analysis.object_name} works on this principle: "
                f"{analysis.overall_working_principle} Its main components are "
                f"{', '.join(c.name for c in analysis.components)}."
            )
            referenced = [c.name for c in analysis.components[:3]]

        suggestions = _generate_follow_ups(analysis, referenced, selected_component)
        return (
            AskAIAnswerPayload(
                answer=answer,
                referenced_components=referenced,
                follow_up_suggestions=suggestions,
            ),
            None,
        )

    def compare_components(
        self,
        session: AnalysisSession,
        component_a: ComponentInfo,
        component_b: ComponentInfo,
        criteria: list[str],
    ) -> tuple[ComponentComparisonPayload, str | None]:
        similarities = _find_component_similarities(session.analysis, component_a, component_b)
        differences = [
            _compare_on_criterion(component_a, component_b, criterion)
            for criterion in criteria
        ]
        relationship = (
            f"Within {session.analysis.object_name}, {component_a.name} ({component_a.purpose}) "
            f"and {component_b.name} ({component_b.purpose}) complement each other to support "
            f"the overall mechanism: {session.analysis.overall_working_principle}"
        )
        summary = (
            f"{component_a.name} primarily handles '{component_a.purpose}' using {component_a.material}, "
            f"whereas {component_b.name} handles '{component_b.purpose}' using {component_b.material}."
        )
        return (
            ComponentComparisonPayload(
                similarities=similarities,
                differences=differences,
                functional_relationship=relationship,
                summary=summary,
            ),
            None,
        )


class InteractiveAIService:
    """Coordinates context storage, Q&A, and component comparison across providers."""

    def __init__(
        self,
        provider: BaseInteractiveAIProvider,
        store: AnalysisContextStore | None = None,
    ) -> None:
        self._provider = provider
        self._store = store or AnalysisContextStore()

    @property
    def provider_name(self) -> str:
        """Return the active AI provider identifier."""
        return self._provider.name

    @property
    def is_live_ai_connected(self) -> bool:
        """Return True when backed by a live Gemini provider."""
        return self._provider.is_live

    @property
    def store(self) -> AnalysisContextStore:
        """Expose the backing context store."""
        return self._store

    def get_status(self) -> AIStatusResponse:
        """Return current AI connection status for frontend capability badges."""
        return AIStatusResponse(
            live_ai_connected=self._provider.is_live,
            provider=self._provider.name,
            model=settings.gemini_model,
            active_sessions=self._store.count(),
        )

    def analyze_and_create_context(
        self,
        image_bytes: bytes,
        mime_type: str,
        filename: str,
        object_hint: str | None = None,
    ) -> AnalysisContextResponse:
        """Analyze an image and initialize a stateful conversation session."""
        analysis, interaction_id = self._provider.analyze_image(
            image_bytes=image_bytes,
            mime_type=mime_type,
            filename=filename,
            object_hint=object_hint,
        )
        session = self._store.create(
            analysis=analysis,
            provider=self._provider.name,
            used_live_ai=self._provider.is_live,
            interaction_id=interaction_id,
            initial_note=f"Uploaded image: {filename}",
        )
        return session.to_response()

    def create_context(self, analysis: ObjectAnalysisSummary) -> AnalysisContextResponse:
        """Seed a conversation session from an existing object analysis summary."""
        session = self._store.create(
            analysis=analysis,
            provider=self._provider.name,
            used_live_ai=self._provider.is_live,
            initial_note=f"Seeded context for {analysis.object_name}",
        )
        return session.to_response()

    def get_context(self, session_id: str) -> AnalysisContextResponse:
        """Fetch an existing analysis session and its conversation history."""
        return self._store.get(session_id).to_response()

    def list_contexts(self) -> list[AnalysisContextResponse]:
        """List all stored analysis sessions."""
        return [s.to_response() for s in self._store.list_all()]

    def clear_chat(self, session_id: str) -> ClearChatResponse:
        """Clear chat turns for a session while keeping its object context intact."""
        updated = self._store.clear_chat(session_id)
        return ClearChatResponse(
            session_id=updated.session_id,
            cleared=True,
            turn_count=len(updated.history),
        )

    def ask(
        self,
        question: str,
        session_id: str | None = None,
        object_context: ObjectAnalysisSummary | None = None,
        selected_component_id: str | None = None,
        chat_history: list[ChatMessageInput] | None = None,
    ) -> AskAIResponse:
        """Answer an object-related question while maintaining analysis context."""
        session = self._resolve_session(session_id=session_id, object_context=object_context)
        selected_comp = (
            _find_component_optional(session.analysis, selected_component_id)
            if selected_component_id
            else None
        )
        payload, interaction_id = self._provider.answer_question(
            session=session,
            question=question,
            selected_component=selected_comp,
            chat_history=chat_history,
        )
        turn = ConversationTurn(
            turn_type="question",
            user_input=question,
            assistant_response=payload.answer,
            referenced_components=payload.referenced_components,
            interaction_id=interaction_id,
            created_at=_utc_now(),
        )
        updated = self._store.append_turn(
            session_id=session.session_id,
            turn=turn,
            interaction_id=interaction_id,
        )
        return AskAIResponse(
            session_id=updated.session_id,
            provider=self._provider.name,
            used_live_ai=self._provider.is_live,
            object_name=updated.analysis.object_name,
            question=question,
            answer=payload.answer,
            reply_markdown=payload.answer,
            referenced_components=payload.referenced_components,
            follow_up_suggestions=payload.follow_up_suggestions,
            interaction_id=interaction_id,
            turn_count=len(updated.history),
        )

    def compare_components(
        self,
        component_a: str,
        component_b: str,
        session_id: str | None = None,
        object_context: ObjectAnalysisSummary | None = None,
        criteria: list[str] | None = None,
    ) -> ComponentComparisonResponse:
        """Compare two components from an analyzed object and store the comparison turn."""
        if component_a.strip().lower() == component_b.strip().lower():
            raise ValueError("Please provide two different components to compare.")

        session = self._resolve_session(session_id=session_id, object_context=object_context)
        resolved_a = _find_component(session.analysis, component_a)
        resolved_b = _find_component(session.analysis, component_b)
        if resolved_a.id == resolved_b.id or resolved_a.name.lower() == resolved_b.name.lower():
            raise ValueError("Both inputs matched the same component; choose two distinct components.")

        normalized_criteria = [
            c.strip().lower()
            for c in (criteria or ["function", "material", "working_principle"])
            if c.strip()
        ]
        if not normalized_criteria:
            normalized_criteria = ["function", "material", "working_principle"]

        payload, interaction_id = self._provider.compare_components(
            session=session,
            component_a=resolved_a,
            component_b=resolved_b,
            criteria=normalized_criteria,
        )
        turn = ConversationTurn(
            turn_type="comparison",
            user_input=f"Compare {resolved_a.name} vs {resolved_b.name} ({', '.join(normalized_criteria)})",
            assistant_response=payload.summary,
            referenced_components=[resolved_a.name, resolved_b.name],
            interaction_id=interaction_id,
            created_at=_utc_now(),
        )
        updated = self._store.append_turn(
            session_id=session.session_id,
            turn=turn,
            interaction_id=interaction_id,
        )
        return ComponentComparisonResponse(
            session_id=updated.session_id,
            provider=self._provider.name,
            used_live_ai=self._provider.is_live,
            object_name=updated.analysis.object_name,
            component_a_id=resolved_a.id,
            component_b_id=resolved_b.id,
            component_a=resolved_a.name,
            component_b=resolved_b.name,
            criteria=normalized_criteria,
            main_difference=_build_main_difference(resolved_a, resolved_b),
            comparison_rows=_build_comparison_table_rows(resolved_a, resolved_b),
            similarities=payload.similarities,
            differences=payload.differences,
            functional_relationship=payload.functional_relationship,
            summary=payload.summary,
            interaction_id=interaction_id,
            turn_count=len(updated.history),
        )

    def _resolve_session(
        self,
        session_id: str | None,
        object_context: ObjectAnalysisSummary | None,
    ) -> AnalysisSession:
        if session_id:
            return self._store.get(session_id)
        if object_context is not None:
            return self._store.create(
                analysis=object_context,
                provider=self._provider.name,
                used_live_ai=self._provider.is_live,
                initial_note=f"Inline context for {object_context.object_name}",
            )
        raise ValueError("Provide either an existing 'session_id' or an 'object_context'.")


def create_default_interactive_ai_service() -> InteractiveAIService:
    """Build the default InteractiveAIService using Gemini when an API key is configured."""
    raw_key = settings.gemini_api_key or os.getenv("GEMINI_API_KEY") or ""
    api_key = raw_key.strip()
    provider: BaseInteractiveAIProvider
    if api_key:
        provider = GeminiInteractiveAIProvider(api_key=api_key, model=settings.gemini_model)
    else:
        provider = LocalInteractiveAIProvider()
    return InteractiveAIService(provider=provider)


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _name_from_filename(filename: str) -> str:
    stem = os.path.splitext(os.path.basename(filename))[0]
    cleaned = re.sub(r"[_-]+", " ", stem).strip()
    return cleaned.title() if cleaned else "Everyday Object"


def _format_context_prompt(
    session: AnalysisSession,
    selected_component: ComponentInfo | None = None,
    external_history: list[ChatMessageInput] | None = None,
) -> str:
    analysis = session.analysis
    components_lines = "\n".join(
        f"- {c.name} (id={c.id}, visibility={c.visibility}, confidence={c.confidence_pct}%): "
        f"purpose={c.purpose}; material={c.material}; working_principle={c.working_principle}"
        for c in analysis.components
    )
    selected_line = (
        f"\nCurrently Selected Component in UI: {selected_component.name} ({selected_component.purpose})"
        if selected_component is not None
        else ""
    )
    if len(session.history) > 1:
        recent_turns = session.history[-5:]
        history_lines = "\n".join(
            f"- [{turn.turn_type}] User: {turn.user_input} | Assistant: {turn.assistant_response}"
            for turn in recent_turns
        )
    elif external_history:
        history_lines = "\n".join(
            f"- [{msg.role}] {msg.content}" for msg in external_history[-6:]
        )
    else:
        history_lines = f"- [analysis] {analysis.overview}"

    return (
        f"Object: {analysis.object_name} ({analysis.category})\n"
        f"Overview: {analysis.overview}\n"
        f"Overall Working Principle: {analysis.overall_working_principle}{selected_line}\n"
        f"Components:\n{components_lines}\n"
        f"Recent Context History:\n{history_lines}"
    )


def _find_component_optional(
    analysis: ObjectAnalysisSummary, query: str
) -> ComponentInfo | None:
    try:
        return _find_component(analysis, query)
    except ComponentNotFoundError:
        return None


def _find_component(analysis: ObjectAnalysisSummary, query: str) -> ComponentInfo:
    normalized = query.strip().lower()
    for component in analysis.components:
        if component.id.lower() == normalized or component.name.lower() == normalized:
            return component
    for component in analysis.components:
        if normalized in component.name.lower() or component.name.lower() in normalized:
            return component
    available = ", ".join(f"{c.name} ({c.id})" for c in analysis.components) or "none"
    raise ComponentNotFoundError(
        f"Component '{query}' not found in '{analysis.object_name}'. Available components: {available}."
    )


def _match_components_in_text(
    components: list[ComponentInfo], text_lower: str
) -> list[ComponentInfo]:
    matches: list[ComponentInfo] = []
    for component in components:
        comp_lower = component.name.lower()
        tokens = [t for t in re.findall(r"[a-z0-9]+", comp_lower) if len(t) > 2]
        if comp_lower in text_lower or component.id.lower() in text_lower or any(
            re.search(rf"\b{re.escape(token)}s?\b", text_lower) for token in tokens
        ):
            matches.append(component)
    return matches


def _contains_pronoun_reference(text_lower: str) -> bool:
    return bool(re.search(r"\b(it|its|that|this|they|them|those|previous|same)\b", text_lower))


def _last_referenced_components(session: AnalysisSession) -> list[ComponentInfo]:
    for turn in reversed(session.history):
        if turn.turn_type in ("question", "comparison") and turn.referenced_components:
            resolved = []
            for name in turn.referenced_components:
                comp = _find_component_optional(session.analysis, name)
                if comp is not None:
                    resolved.append(comp)
            if resolved:
                return resolved
    return []


def _build_component_answer(
    analysis: ObjectAnalysisSummary,
    matched: list[ComponentInfo],
    question_lower: str,
) -> str:
    asks_material = any(k in question_lower for k in ("material", "made of", "plastic", "metal"))
    asks_principle = any(k in question_lower for k in ("how", "work", "principle", "operate"))
    asks_function = any(k in question_lower for k in ("why", "function", "purpose", "role", "do"))

    details: list[str] = []
    for comp in matched:
        if asks_material and not (asks_principle or asks_function):
            details.append(f"{comp.name} is typically made of {comp.material}.")
        elif asks_principle and not (asks_material or asks_function):
            details.append(f"{comp.name} works by: {comp.working_principle}")
        elif asks_function and not (asks_material or asks_principle):
            details.append(f"The function of {comp.name} is: {comp.purpose}")
        else:
            details.append(
                f"{comp.name} (material: {comp.material}) serves to {comp.purpose.rstrip('.')} "
                f"and operates as follows: {comp.working_principle}"
            )
    return f"In {analysis.object_name}: " + " ".join(details)


def _generate_follow_ups(
    analysis: ObjectAnalysisSummary,
    referenced: list[str],
    selected_component: ComponentInfo | None = None,
) -> list[str]:
    suggestions: list[str] = []
    focus_comp = selected_component or (analysis.components[0] if analysis.components else None)
    if focus_comp is not None:
        suggestions.append(f"What happens if {focus_comp.name} breaks?")
        if focus_comp.likely_materials:
            suggestions.append(
                f"Why is {focus_comp.name} made of {focus_comp.likely_materials[0]}?"
            )
    suggestions.append(f"Explain how {analysis.object_name} works like I'm 12")
    unreferenced = [c.name for c in analysis.components if c.name not in referenced]
    if unreferenced:
        suggestions.append(f"What is the role of the {unreferenced[0]}?")
    for q in analysis.starter_questions:
        if q not in suggestions:
            suggestions.append(q)
    return suggestions[:5]


def _tokenize_meaningful(text: str) -> set[str]:
    return {
        token
        for token in re.findall(r"[a-z0-9]+", text.lower())
        if len(token) > 2 and token not in _STOPWORDS
    }


def _find_component_similarities(
    analysis: ObjectAnalysisSummary,
    comp_a: ComponentInfo,
    comp_b: ComponentInfo,
) -> list[str]:
    similarities = [
        f"Both {comp_a.name} and {comp_b.name} are essential components of {analysis.object_name}."
    ]
    if comp_a.visibility == comp_b.visibility:
        vis_label = "visible in the photo" if comp_a.visibility == "visible" else "hidden inside the assembly"
        similarities.append(f"Both parts are {vis_label}.")
    shared_materials = _tokenize_meaningful(comp_a.material) & _tokenize_meaningful(comp_b.material)
    if shared_materials:
        similarities.append(
            f"Shared material characteristics: {', '.join(sorted(shared_materials))}."
        )
    shared_mechanisms = _tokenize_meaningful(comp_a.working_principle) & _tokenize_meaningful(
        comp_b.working_principle
    )
    if shared_mechanisms:
        similarities.append(
            f"Related operating concepts: {', '.join(sorted(shared_mechanisms))}."
        )
    return similarities


def _build_main_difference(comp_a: ComponentInfo, comp_b: ComponentInfo) -> str:
    if comp_a.visibility != comp_b.visibility:
        vis = comp_a if comp_a.visibility == "visible" else comp_b
        hid = comp_b if comp_a.visibility == "visible" else comp_a
        return (
            f"{vis.name} is visible on the outside, while {hid.name} is hidden inside."
        )
    return (
        f"{comp_a.name} focuses on {comp_a.short_tag.lower()}, while "
        f"{comp_b.name} handles {comp_b.short_tag.lower()}."
    )


def _build_comparison_table_rows(
    comp_a: ComponentInfo,
    comp_b: ComponentInfo,
) -> list[ComparisonTableRow]:
    return [
        ComparisonTableRow(
            property="Can we see it?",
            component_a_value="Visible in photo" if comp_a.visibility == "visible" else "Hidden inside",
            component_b_value="Visible in photo" if comp_b.visibility == "visible" else "Hidden inside",
        ),
        ComparisonTableRow(
            property="Confidence",
            component_a_value=f"{comp_a.confidence} ({comp_a.confidence_pct}%)",
            component_b_value=f"{comp_b.confidence} ({comp_b.confidence_pct}%)",
        ),
        ComparisonTableRow(
            property="What it does",
            component_a_value=comp_a.plain_english,
            component_b_value=comp_b.plain_english,
        ),
        ComparisonTableRow(
            property="Think of it like",
            component_a_value=comp_a.analogy,
            component_b_value=comp_b.analogy,
        ),
        ComparisonTableRow(
            property="Likely material",
            component_a_value=", ".join(comp_a.likely_materials),
            component_b_value=", ".join(comp_b.likely_materials),
        ),
        ComparisonTableRow(
            property="How it works",
            component_a_value=comp_a.working_principle,
            component_b_value=comp_b.working_principle,
        ),
    ]


def _compare_on_criterion(
    comp_a: ComponentInfo,
    comp_b: ComponentInfo,
    criterion: str,
) -> ComponentAttributeDiff:
    key = criterion.strip().lower().replace(" ", "_")
    if key in ("function", "role", "purpose"):
        return ComponentAttributeDiff(
            aspect="Function",
            component_a_detail=comp_a.purpose,
            component_b_detail=comp_b.purpose,
            comparison_note=(
                f"{comp_a.name} focuses on '{comp_a.purpose}', while {comp_b.name} "
                f"focuses on '{comp_b.purpose}'."
            ),
        )
    if key in ("material", "materials", "likely_materials", "composition"):
        same_material = comp_a.material.strip().lower() == comp_b.material.strip().lower()
        note = (
            f"Both use {comp_a.material}."
            if same_material
            else f"{comp_a.name} uses {comp_a.material}, whereas {comp_b.name} uses {comp_b.material}."
        )
        return ComponentAttributeDiff(
            aspect="Material",
            component_a_detail=comp_a.material,
            component_b_detail=comp_b.material,
            comparison_note=note,
        )
    if key in ("working_principle", "mechanism", "operation"):
        return ComponentAttributeDiff(
            aspect="Working Principle",
            component_a_detail=comp_a.working_principle,
            component_b_detail=comp_b.working_principle,
            comparison_note=(
                f"{comp_a.name} operates via '{comp_a.working_principle}', whereas {comp_b.name} "
                f"operates via '{comp_b.working_principle}'."
            ),
        )
    if key in ("visibility", "can_we_see_it"):
        return ComponentAttributeDiff(
            aspect="Visibility",
            component_a_detail=comp_a.visibility,
            component_b_detail=comp_b.visibility,
            comparison_note=(
                f"{comp_a.name} is {comp_a.visibility}, while {comp_b.name} is {comp_b.visibility}."
            ),
        )
    if key in ("confidence", "confidence_pct"):
        return ComponentAttributeDiff(
            aspect="Confidence",
            component_a_detail=f"{comp_a.confidence} ({comp_a.confidence_pct}%)",
            component_b_detail=f"{comp_b.confidence} ({comp_b.confidence_pct}%)",
            comparison_note=(
                f"{comp_a.name} has {comp_a.confidence_pct}% confidence vs "
                f"{comp_b.name} at {comp_b.confidence_pct}%."
            ),
        )

    return ComponentAttributeDiff(
        aspect=criterion.replace("_", " ").title(),
        component_a_detail=f"{comp_a.name}: {comp_a.purpose} ({comp_a.material})",
        component_b_detail=f"{comp_b.name}: {comp_b.purpose} ({comp_b.material})",
        comparison_note=(
            f"Evaluated {criterion} based on each component's material and operating role."
        ),
    )
