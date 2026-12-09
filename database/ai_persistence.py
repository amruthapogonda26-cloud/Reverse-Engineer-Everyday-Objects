"""PostgreSQL persistence bridge connecting InteractiveAIService to database/crud.py."""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from typing import Any

from app.models.schemas import (
    ComponentInfo,
    ConversationTurn,
    ModelAssetInfo,
    ObjectAnalysisSummary,
    WorkingStepInfo,
)
from database.crud import (
    delete_analysis,
    get_all_analyses,
    get_analysis,
    get_chat_messages,
    save_analysis,
    save_chat_message,
    update_analysis,
)

_SESSION_TAG_PREFIX = "[reod_session:"
_SESSION_TAG_RE = re.compile(r"^\[reod_session:([^\]]+)\]\n?")


def _pct_to_unit_score(pct: Any, default: float = 0.85) -> float:
    """Convert a 0-100 percentage or 0.0-1.0 score into a NUMERIC(4, 3) value (< 10.0)."""
    try:
        val = float(pct)
    except (TypeError, ValueError):
        val = default * 100.0
    if val > 1.0:
        val = val / 100.0
    clamped = max(0.0, min(0.999, val))
    return round(clamped, 3)


def _unit_score_to_pct(score: Any, default: int = 85) -> int:
    """Convert a stored score back into a 0-100 integer percentage."""
    if score is None:
        return default
    try:
        val = float(score)
    except (TypeError, ValueError):
        return default
    if val <= 1.0:
        return max(0, min(100, int(round(val * 100.0))))
    return max(0, min(100, int(round(val))))


def _format_stored_message(session_id: str, turn: ConversationTurn) -> str:
    """Encode a ConversationTurn with session metadata so multi-session history stays exact."""
    meta = {
        "session_id": session_id,
        "turn_type": turn.turn_type,
        "user_input": turn.user_input,
        "assistant_response": turn.assistant_response,
        "referenced_components": turn.referenced_components,
        "interaction_id": turn.interaction_id,
        "created_at": turn.created_at.isoformat(),
    }
    return f"{_SESSION_TAG_PREFIX}{json.dumps(meta)}]\n{turn.assistant_response}"


def _parse_stored_message(row: dict[str, Any]) -> tuple[str | None, ConversationTurn]:
    """Decode a chat_messages row back into (session_id, ConversationTurn)."""
    raw_msg = str(row.get("message") or "")
    role = str(row.get("role") or "assistant")
    created_at = row.get("created_at")
    if not isinstance(created_at, datetime):
        created_at = datetime.now(timezone.utc)
    elif created_at.tzinfo is None:
        created_at = created_at.replace(tzinfo=timezone.utc)

    match = _SESSION_TAG_RE.match(raw_msg)
    if match:
        try:
            meta = json.loads(match.group(1))
            parsed_dt_str = meta.get("created_at")
            turn_dt = (
                datetime.fromisoformat(parsed_dt_str)
                if isinstance(parsed_dt_str, str)
                else created_at
            )
            if turn_dt.tzinfo is None:
                turn_dt = turn_dt.replace(tzinfo=timezone.utc)
            turn_type = meta.get("turn_type")
            if turn_type not in ("analysis", "question", "comparison"):
                turn_type = "question" if role == "user" else "analysis"
            return (
                str(meta.get("session_id")) if meta.get("session_id") else None,
                ConversationTurn(
                    turn_type=turn_type,
                    user_input=str(meta.get("user_input") or ""),
                    assistant_response=str(
                        meta.get("assistant_response") or raw_msg[match.end() :]
                    ),
                    referenced_components=[
                        str(c) for c in (meta.get("referenced_components") or [])
                    ],
                    interaction_id=(
                        str(meta["interaction_id"])
                        if meta.get("interaction_id")
                        else None
                    ),
                    created_at=turn_dt,
                ),
            )
        except (ValueError, TypeError):
            pass

    return (
        None,
        ConversationTurn(
            turn_type="analysis" if role == "assistant" else "question",
            user_input="" if role == "assistant" else raw_msg,
            assistant_response=raw_msg,
            referenced_components=[],
            interaction_id=None,
            created_at=created_at,
        ),
    )


def persist_analysis_session(
    *,
    session_id: str,
    analysis: ObjectAnalysisSummary,
    provider: str,
    used_live_ai: bool,
    interaction_id: str | None = None,
    initial_note: str | None = None,
) -> int:
    """Save a new ObjectAnalysisSummary and its initial turn into PostgreSQL."""
    analysis_dict = analysis.model_dump()
    raw_bundle = {
        "session_id": session_id,
        "provider": provider,
        "used_live_ai": used_live_ai,
        "initial_interaction_id": interaction_id,
        "last_interaction_id": interaction_id,
        "initial_note": initial_note or f"Analyze {analysis.object_name}",
        "analysis": analysis_dict,
    }

    mapped_components = []
    for comp in analysis.components:
        mapped_components.append(
            {
                "component_name": comp.name,
                "description": comp.plain_english or comp.purpose,
                "material": comp.material or ", ".join(comp.likely_materials),
                "function": comp.function or comp.purpose,
                "confidence": comp.confidence,
                "confidence_score": _pct_to_unit_score(comp.confidence_pct, default=0.85),
                "visibility_status": comp.visibility,
                "relationship_description": comp.analogy or comp.material_notes,
            }
        )

    mapped_steps = []
    for step in analysis.working_steps:
        mapped_steps.append(
            {
                "step_number": step.step_number,
                "step_title": step.title,
                "description": step.description,
            }
        )

    model_asset = analysis.model_asset
    db_id = save_analysis(
        {
            "object_name": analysis.object_name,
            "category": analysis.category,
            "summary": analysis.summary or analysis.overview,
            "confidence": analysis.identification_confidence,
            "confidence_score": _pct_to_unit_score(analysis.identification_confidence_pct, default=0.90),
            "image_path_or_blob_ref": analysis.reference_image_path or None,
            "raw_json": json.dumps(raw_bundle),
            "model_source_type": model_asset.source_type if model_asset else None,
            "model_asset_ref": model_asset.asset_path if model_asset else None,
            "components": mapped_components,
            "working_steps": mapped_steps,
        }
    )

    initial_turn = ConversationTurn(
        turn_type="analysis",
        user_input=raw_bundle["initial_note"],
        assistant_response=analysis.overview or analysis.summary,
        referenced_components=[c.name for c in analysis.components],
        interaction_id=interaction_id,
        created_at=datetime.now(timezone.utc),
    )
    save_chat_message(
        analysis_id=db_id,
        role="assistant",
        message=_format_stored_message(session_id, initial_turn),
    )
    return db_id


def append_session_turn(
    *,
    db_analysis_id: int,
    session_id: str,
    turn: ConversationTurn,
    last_interaction_id: str | None,
    raw_bundle: dict[str, Any] | None = None,
) -> None:
    """Persist a conversation turn and update last_interaction_id in PostgreSQL."""
    role = "user" if turn.user_input and not turn.assistant_response else "assistant"
    save_chat_message(
        analysis_id=db_analysis_id,
        role=role,
        message=_format_stored_message(session_id, turn),
    )

    if raw_bundle is not None:
        updated_bundle = dict(raw_bundle)
        updated_bundle["last_interaction_id"] = last_interaction_id
        update_analysis(db_analysis_id, {"raw_json": json.dumps(updated_bundle)})


def load_all_persisted_sessions() -> list[dict[str, Any]]:
    """Load saved sessions from PostgreSQL and reconstruct session state dictionaries."""
    results: list[dict[str, Any]] = []
    for summary_row in get_all_analyses():
        db_id = summary_row["id"]
        full = get_analysis(db_id)
        if not full:
            continue
        session_row = full["analysis"]
        raw_json_val = session_row.get("raw_json")
        bundle: dict[str, Any] = {}
        if isinstance(raw_json_val, dict):
            bundle = raw_json_val
        elif isinstance(raw_json_val, str) and raw_json_val.strip():
            try:
                parsed = json.loads(raw_json_val)
                if isinstance(parsed, dict):
                    bundle = parsed
            except ValueError:
                bundle = {}

        session_id = str(bundle.get("session_id") or f"db_{db_id}")
        provider = str(bundle.get("provider") or session_row.get("model_source_type") or "postgres")
        used_live_ai = bool(bundle.get("used_live_ai", False))
        initial_interaction_id = bundle.get("initial_interaction_id")
        last_interaction_id = bundle.get("last_interaction_id", initial_interaction_id)

        if isinstance(bundle.get("analysis"), dict):
            analysis_obj = ObjectAnalysisSummary.model_validate(bundle["analysis"])
        else:
            comps = [
                ComponentInfo(
                    name=str(c.get("component_name") or "Component"),
                    purpose=str(c.get("function") or c.get("description") or "Part of assembly"),
                    working_principle=str(c.get("description") or c.get("function") or "Operates within assembly"),
                    material=str(c.get("material") or "Composite"),
                    visibility="inferred" if c.get("visibility_status") == "inferred" else "visible",
                    confidence=c.get("confidence") if c.get("confidence") in ("High", "Medium", "Low") else "Medium",
                    confidence_pct=_unit_score_to_pct(c.get("confidence_score"), default=80),
                )
                for c in full["components"]
            ]
            steps = [
                WorkingStepInfo(
                    step_number=int(s.get("step_number") or idx + 1),
                    title=str(s.get("step_title") or f"Step {idx + 1}"),
                    description=str(s.get("description") or ""),
                )
                for idx, s in enumerate(full["working_steps"])
            ]
            conf_score = _unit_score_to_pct(session_row.get("confidence_score"), default=85)
            conf_tier = (
                session_row.get("confidence")
                if session_row.get("confidence") in ("High", "Medium", "Low")
                else "High"
            )
            asset = None
            if session_row.get("model_source_type") or session_row.get("model_asset_ref"):
                asset = ModelAssetInfo(
                    source_type=(
                        session_row["model_source_type"]
                        if session_row.get("model_source_type") in ("demo_placeholder", "matched_library", "ai_generated")
                        else "demo_placeholder"
                    ),
                    asset_path=str(session_row.get("model_asset_ref") or ""),
                )
            analysis_obj = ObjectAnalysisSummary(
                object_name=str(session_row.get("object_name") or "Everyday Object"),
                category=str(session_row.get("category") or "Everyday Object"),
                summary=str(session_row.get("summary") or ""),
                identification_confidence=conf_tier,
                identification_confidence_pct=conf_score,
                reference_image_path=str(session_row.get("image_path_or_blob_ref") or ""),
                model_asset=asset,
                components=comps,
                working_steps=steps,
            )

        history: list[ConversationTurn] = []
        for msg_row in get_chat_messages(db_id):
            msg_session_id, turn = _parse_stored_message(msg_row)
            if msg_session_id is None or msg_session_id == session_id:
                history.append(turn)

        if not history:
            created_at = session_row.get("created_at")
            if not isinstance(created_at, datetime):
                created_at = datetime.now(timezone.utc)
            elif created_at.tzinfo is None:
                created_at = created_at.replace(tzinfo=timezone.utc)
            history.append(
                ConversationTurn(
                    turn_type="analysis",
                    user_input=str(bundle.get("initial_note") or f"Analyze {analysis_obj.object_name}"),
                    assistant_response=analysis_obj.overview or analysis_obj.summary,
                    referenced_components=[c.name for c in analysis_obj.components],
                    interaction_id=initial_interaction_id,
                    created_at=created_at,
                )
            )

        results.append(
            {
                "db_id": db_id,
                "session_id": session_id,
                "provider": provider,
                "used_live_ai": used_live_ai,
                "analysis": analysis_obj,
                "initial_interaction_id": initial_interaction_id,
                "last_interaction_id": last_interaction_id,
                "history": history,
                "raw_bundle": bundle,
            }
        )
    return results


def delete_persisted_session(db_id: int) -> bool:
    """Delete a persisted analysis session from PostgreSQL."""
    return delete_analysis(db_id)
