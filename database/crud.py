from sqlalchemy import text

from database.connection import engine


def save_analysis(analysis_data: dict) -> int:
    """
    Save an object analysis along with its components and working steps
    inside a single database transaction, and return the new analysis ID.
    """
    components = analysis_data.get("components", [])
    working_steps = analysis_data.get("working_steps", [])

    # engine.begin() starts a transaction:
    # - Commits automatically if everything succeeds
    # - Rolls back automatically if any error occurs
    with engine.begin() as conn:
        session_result = conn.execute(
            text(
                """
                INSERT INTO analysis_sessions (
                    object_name,
                    category,
                    summary,
                    confidence,
                    confidence_score,
                    image_path_or_blob_ref,
                    raw_json,
                    model_source_type,
                    model_asset_ref
                )
                VALUES (
                    :object_name,
                    :category,
                    :summary,
                    :confidence,
                    :confidence_score,
                    :image_path_or_blob_ref,
                    :raw_json,
                    :model_source_type,
                    :model_asset_ref
                )
                RETURNING id
                """
            ),
            {
                "object_name": analysis_data["object_name"],
                "category": analysis_data.get("category"),
                "summary": analysis_data.get("summary") or analysis_data.get("description"),
                "confidence": analysis_data.get("confidence"),
                "confidence_score": analysis_data.get("confidence_score"),
                "image_path_or_blob_ref": analysis_data.get("image_path_or_blob_ref"),
                "raw_json": analysis_data.get("raw_json"),
                "model_source_type": analysis_data.get("model_source_type"),
                "model_asset_ref": analysis_data.get("model_asset_ref"),
            },
        )
        analysis_id = session_result.scalar_one()

        for comp in components:
            conn.execute(
                text(
                    """
                    INSERT INTO component_items (
                        analysis_session_id,
                        component_name,
                        description,
                        material,
                        function,
                        confidence,
                        confidence_score,
                        visibility_status,
                        relationship_description
                    )
                    VALUES (
                        :analysis_session_id,
                        :component_name,
                        :description,
                        :material,
                        :function,
                        :confidence,
                        :confidence_score,
                        :visibility_status,
                        :relationship_description
                    )
                    """
                ),
                {
                    "analysis_session_id": analysis_id,
                    "component_name": comp["component_name"],
                    "description": comp.get("description"),
                    "material": comp.get("material"),
                    "function": comp.get("function") or comp.get("purpose"),
                    "confidence": comp.get("confidence_label") or comp.get("confidence"),
                    "confidence_score": comp.get("confidence_score"),
                    "visibility_status": comp.get("visibility_status"),
                    "relationship_description": comp.get("relationship_description"),
                },
            )

        for step in working_steps:
            conn.execute(
                text(
                    """
                    INSERT INTO working_steps (
                        analysis_session_id,
                        step_number,
                        step_title,
                        description
                    )
                    VALUES (
                        :analysis_session_id,
                        :step_number,
                        :step_title,
                        :description
                    )
                    """
                ),
                {
                    "analysis_session_id": analysis_id,
                    "step_number": step["step_number"],
                    "step_title": step.get("step_title"),
                    "description": step["description"],
                },
            )

    return analysis_id

def get_analysis(analysis_id: int) -> dict | None:
    """
    Retrieve a single analysis session by ID, along with its ordered
    components and working steps. Returns None if not found.
    """
    with engine.connect() as conn:
        session_row = (
            conn.execute(
                text(
                    """
                    SELECT
                        id,
                        object_name,
                        category,
                        summary,
                        confidence,
                        confidence_score,
                        image_path_or_blob_ref,
                        raw_json,
                        model_source_type,
                        model_asset_ref,
                        created_at
                    FROM analysis_sessions
                    WHERE id = :analysis_id
                    """
                ),
                {"analysis_id": analysis_id},
            )
            .mappings()
            .first()
        )

        if session_row is None:
            return None

        component_rows = (
            conn.execute(
                text(
                    """
                    SELECT
                        id,
                        analysis_session_id,
                        component_name,
                        description,
                        material,
                        function,
                        confidence,
                        confidence_score,
                        visibility_status,
                        relationship_description,
                        created_at
                    FROM component_items
                    WHERE analysis_session_id = :analysis_id
                    ORDER BY id
                    """
                ),
                {"analysis_id": analysis_id},
            )
            .mappings()
            .all()
        )

        step_rows = (
            conn.execute(
                text(
                    """
                    SELECT
                        id,
                        analysis_session_id,
                        step_number,
                        step_title,
                        description,
                        created_at
                    FROM working_steps
                    WHERE analysis_session_id = :analysis_id
                    ORDER BY step_number, id
                    """
                ),
                {"analysis_id": analysis_id},
            )
            .mappings()
            .all()
        )

    return {
        "analysis": dict(session_row),
        "components": [dict(row) for row in component_rows],
        "working_steps": [dict(row) for row in step_rows],
    }

def get_all_analyses() -> list[dict]:
    """
    Retrieve a summary list of all saved analysis sessions, ordered
    from newest to oldest.
    """
    with engine.connect() as conn:
        rows = (
            conn.execute(
                text(
                    """
                    SELECT
                        id,
                        object_name,
                        category,
                        summary,
                        confidence,
                        confidence_score,
                        image_path_or_blob_ref,
                        model_source_type,
                        model_asset_ref,
                        created_at
                    FROM analysis_sessions
                    ORDER BY created_at DESC, id DESC
                    """
                )
            )
            .mappings()
            .all()
        )

    return [dict(row) for row in rows]

def update_analysis(analysis_id: int, updates: dict) -> bool:
    """
    Update allowed fields of an existing analysis_sessions record by ID.
    Returns True if a row was updated, or False if no matching ID was found
    or no allowed fields were provided.
    """
    allowed_fields = {
        "object_name",
        "category",
        "summary",
        "confidence",
        "confidence_score",
        "image_path_or_blob_ref",
        "raw_json",
        "model_source_type",
        "model_asset_ref",
    }

    filtered_updates = {
        key: value for key, value in updates.items() if key in allowed_fields
    }

    if not filtered_updates:
        return False

    set_clauses = [f"{col} = :{col}" for col in filtered_updates]
    params = dict(filtered_updates)
    params["analysis_id"] = analysis_id

    sql = f"""
        UPDATE analysis_sessions
        SET {", ".join(set_clauses)}
        WHERE id = :analysis_id
        RETURNING id
    """

    with engine.begin() as conn:
        updated_id = conn.execute(text(sql), params).scalar_one_or_none()

    return updated_id is not None

def delete_analysis(analysis_id: int) -> bool:
    """
    Delete an analysis_sessions record by ID inside a transaction.
    Related component_items, working_steps, and chat_messages are deleted
    automatically by the database's ON DELETE CASCADE foreign keys.
    Returns True if a row was deleted, or False if no matching ID existed.
    """
    with engine.begin() as conn:
        deleted_id = conn.execute(
            text(
                """
                DELETE FROM analysis_sessions
                WHERE id = :analysis_id
                RETURNING id
                """
            ),
            {"analysis_id": analysis_id},
        ).scalar_one_or_none()

    return deleted_id is not None

def save_chat_message(analysis_id: int, role: str, message: str) -> int:
    """
    Save a single chat message ('user' or 'assistant') linked to an
    existing analysis_sessions record, and return the new message ID.
    """
    with engine.begin() as conn:
        message_id = conn.execute(
            text(
                """
                INSERT INTO chat_messages (
                    analysis_session_id,
                    role,
                    message
                )
                VALUES (
                    :analysis_session_id,
                    :role,
                    :message
                )
                RETURNING id
                """
            ),
            {
                "analysis_session_id": analysis_id,
                "role": role,
                "message": message,
            },
        ).scalar_one()

    return message_id

def get_chat_messages(analysis_id: int) -> list[dict]:
    """
    Retrieve all chat messages for a given analysis_session_id in
    chronological order (oldest to newest).
    """
    with engine.connect() as conn:
        rows = (
            conn.execute(
                text(
                    """
                    SELECT
                        id,
                        analysis_session_id,
                        role,
                        message,
                        created_at
                    FROM chat_messages
                    WHERE analysis_session_id = :analysis_id
                    ORDER BY created_at ASC, id ASC
                    """
                ),
                {"analysis_id": analysis_id},
            )
            .mappings()
            .all()
        )

    return [dict(row) for row in rows]

def save_ai_analysis_result(ai_payload: dict) -> int:
    """
    Adapter/helper for Phase 5 integration: maps a proposed AI analysis JSON
    dictionary onto save_analysis() and returns the new analysis ID.
    Note: Confirm the final JSON schema with Member 2 once AI code is ready.
    """
    mapped_components = []
    for comp in ai_payload.get("components", []):
        mapped_components.append(
            {
                "component_name": comp["component_name"],
                "description": comp.get("description"),
                "material": comp.get("material"),
                "function": comp.get("function") or comp.get("purpose"),
                "confidence": comp.get("confidence_label"),
                "confidence_score": comp.get("confidence"),
                "visibility_status": comp.get("visibility_status"),
                "relationship_description": comp.get("relationship_description"),
            }
        )

    mapped_steps = []
    for step in ai_payload.get("working_steps", []):
        mapped_steps.append(
            {
                "step_number": step["step_number"],
                "step_title": step.get("step_title"),
                "description": step["description"],
            }
        )

    normalized_data = {
        "object_name": ai_payload["object_name"],
        "category": ai_payload.get("category"),
        "summary": ai_payload.get("summary") or ai_payload.get("description"),
        "confidence": ai_payload.get("confidence_label"),
        "confidence_score": ai_payload.get("overall_confidence"),
        "image_path_or_blob_ref": ai_payload.get("image_path_or_blob_ref"),
        "raw_json": ai_payload.get("raw_json"),
        "model_source_type": ai_payload.get("model_source_type") or "vision_llm",
        "model_asset_ref": ai_payload.get("model_asset_ref"),
        "components": mapped_components,
        "working_steps": mapped_steps,
    }

    return save_analysis(normalized_data)

__all__ = [
    "save_analysis",
    "get_analysis",
    "get_all_analyses",
    "update_analysis",
    "delete_analysis",
    "save_chat_message",
    "get_chat_messages",
    "save_ai_analysis_result",
]