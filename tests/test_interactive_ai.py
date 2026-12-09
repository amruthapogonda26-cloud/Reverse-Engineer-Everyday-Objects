"""Tests for Phase 6 interactive AI Q&A, component comparison, and context tracking."""

from __future__ import annotations

import io
from pathlib import Path
from types import SimpleNamespace
from typing import Any

from fastapi.testclient import TestClient
from PIL import Image, ImageDraw
import pytest

import app.api.routes as routes_module
from app.config import Settings
from app.main import app
from app.models.schemas import (
    AskAIAnswerPayload,
    ComponentAttributeDiff,
    ComponentComparisonPayload,
    ObjectAnalysisSummary,
)
from app.services.interactive_ai import (
    GeminiInteractiveAIProvider,
    InteractiveAIService,
    LocalInteractiveAIProvider,
)

client = TestClient(app)


@pytest.fixture(autouse=True)
def _isolate_interactive_ai_service(monkeypatch: pytest.MonkeyPatch) -> None:
    """Keep API integration tests deterministic and offline regardless of .env API keys."""
    local_service = InteractiveAIService(provider=LocalInteractiveAIProvider())
    monkeypatch.setattr(routes_module, "_interactive_ai", local_service)


def _sample_pen_analysis() -> dict[str, Any]:
    return {
        "object_name": "Ballpoint Pen",
        "overview": "A handheld writing instrument that transfers oil-based ink using a rolling metal ball.",
        "components": [
            {
                "name": "Tungsten Carbide Ball",
                "function": "Rolls smoothly on paper to transfer ink evenly from the reservoir.",
                "material": "Tungsten carbide alloy",
                "working_principle": "Rotates inside a precision socket via friction against paper.",
            },
            {
                "name": "Ink Reservoir Tube",
                "function": "Stores viscous ink and feeds it toward the writing tip.",
                "material": "Polypropylene plastic",
                "working_principle": "Uses gravity and capillary action as ink is drawn onto the ball.",
            },
            {
                "name": "Click Spring",
                "function": "Retracts and extends the ink cartridge when clicked.",
                "material": "Stainless steel",
                "working_principle": "Stores and releases elastic mechanical energy under compression.",
            },
        ],
        "overall_working_principle": (
            "Clicking the top compresses the steel spring to extend the tip; as the tungsten "
            "carbide ball rolls across paper, gravity and capillary action pull ink from the plastic tube."
        ),
        "safety_or_care_notes": [
            "Retract the tip when not in use to prevent ink from drying or staining."
        ],
    }


def _make_sample_png() -> bytes:
    img = Image.new("RGB", (100, 100), color=(20, 20, 20))
    draw = ImageDraw.Draw(img)
    draw.rectangle([25, 25, 75, 75], fill=(230, 230, 230))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def test_context_creation_and_multi_turn_ask_ai() -> None:
    ctx_resp = client.post("/api/v1/ai/context", json=_sample_pen_analysis())
    assert ctx_resp.status_code == 201
    ctx_body = ctx_resp.json()
    session_id = ctx_body["session_id"]
    assert ctx_body["analysis"]["object_name"] == "Ballpoint Pen"
    assert ctx_body["turn_count"] == 1

    # Turn 2: Ask about a specific component
    q1 = client.post(
        "/api/v1/ai/ask",
        json={
            "session_id": session_id,
            "question": "How does the Click Spring work?",
        },
    )
    assert q1.status_code == 200
    q1_body = q1.json()
    assert "Click Spring" in q1_body["referenced_components"]
    assert "elastic mechanical energy" in q1_body["answer"]
    assert q1_body["turn_count"] == 2

    # Turn 3: Pronoun follow-up relying on maintained context from Turn 2
    q2 = client.post(
        "/api/v1/ai/ask",
        json={
            "session_id": session_id,
            "question": "What material is it made of?",
        },
    )
    assert q2.status_code == 200
    q2_body = q2.json()
    assert "Click Spring" in q2_body["referenced_components"]
    assert "Stainless steel" in q2_body["answer"]
    assert q2_body["turn_count"] == 3

    # Verify stored context history reflects all turns
    history_resp = client.get(f"/api/v1/ai/context/{session_id}")
    assert history_resp.status_code == 200
    history_body = history_resp.json()
    assert history_body["turn_count"] == 3
    assert [t["turn_type"] for t in history_body["history"]] == [
        "analysis",
        "question",
        "question",
    ]


def test_component_comparison_generates_structured_results() -> None:
    ctx_resp = client.post("/api/v1/ai/context", json=_sample_pen_analysis())
    session_id = ctx_resp.json()["session_id"]

    cmp_resp = client.post(
        "/api/v1/ai/compare",
        json={
            "session_id": session_id,
            "component_a": "Tungsten Carbide Ball",
            "component_b": "Ink Reservoir Tube",
            "criteria": ["function", "material", "working_principle"],
        },
    )
    assert cmp_resp.status_code == 200
    body = cmp_resp.json()
    assert body["object_name"] == "Ballpoint Pen"
    assert body["component_a"] == "Tungsten Carbide Ball"
    assert body["component_b"] == "Ink Reservoir Tube"
    assert len(body["similarities"]) >= 1
    assert [d["aspect"] for d in body["differences"]] == [
        "Function",
        "Material",
        "Working Principle",
    ]
    assert "Tungsten carbide alloy" in body["differences"][1]["component_a_detail"]
    assert "Polypropylene plastic" in body["differences"][1]["component_b_detail"]
    assert "Ballpoint Pen" in body["functional_relationship"]
    assert body["turn_count"] == 2


def test_analyze_image_creates_context_and_error_cases() -> None:
    png_bytes = _make_sample_png()
    resp = client.post(
        "/api/v1/ai/analyze-context?object_hint=Desk%20Lamp",
        files={"file": ("desk_lamp.png", png_bytes, "image/png")},
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["analysis"]["object_name"] == "Desk Lamp"
    session_id = body["session_id"]

    # Asking without session_id or object_context returns 400
    bad_ask = client.post("/api/v1/ai/ask", json={"question": "What is this?"})
    assert bad_ask.status_code == 400

    # Unknown session returns 404
    missing_ctx = client.get("/api/v1/ai/context/does-not-exist")
    assert missing_ctx.status_code == 404

    # Comparing identical components returns 400
    same_cmp = client.post(
        "/api/v1/ai/compare",
        json={
            "session_id": session_id,
            "component_a": "Main Body",
            "component_b": "Main Body",
        },
    )
    assert same_cmp.status_code == 400

    # Comparing missing component returns 400
    missing_cmp = client.post(
        "/api/v1/ai/compare",
        json={
            "session_id": session_id,
            "component_a": body["analysis"]["components"][0]["name"],
            "component_b": "Nonexistent Part",
        },
    )
    assert missing_cmp.status_code == 400


def test_gemini_provider_chains_previous_interaction_id() -> None:
    calls: list[dict[str, Any]] = []

    analysis_payload = ObjectAnalysisSummary.model_validate(_sample_pen_analysis())
    ask_payload = AskAIAnswerPayload(
        answer="The Click Spring stores elastic energy to extend the pen tip.",
        referenced_components=["Click Spring"],
        follow_up_suggestions=["What material is the spring made of?"],
    )
    compare_payload = ComponentComparisonPayload(
        similarities=["Both are inside the Ballpoint Pen."],
        differences=[
            ComponentAttributeDiff(
                aspect="Material",
                component_a_detail="Tungsten carbide alloy",
                component_b_detail="Stainless steel",
                comparison_note="Both use durable metals suited to wear or elasticity.",
            )
        ],
        functional_relationship="The spring extends the cartridge tipped by the rolling ball.",
        summary="The ball transfers ink while the spring controls tip retraction.",
    )

    responses = [
        SimpleNamespace(id="int_1", output_text=analysis_payload.model_dump_json()),
        SimpleNamespace(id="int_2", output_text=ask_payload.model_dump_json()),
        SimpleNamespace(id="int_3", output_text=compare_payload.model_dump_json()),
    ]

    class _FakeInteractions:
        def create(self, **kwargs: Any) -> Any:
            calls.append(kwargs)
            return responses[len(calls) - 1]

    provider = GeminiInteractiveAIProvider.__new__(GeminiInteractiveAIProvider)
    provider._client = SimpleNamespace(interactions=_FakeInteractions())
    provider._model = "gemini-4-hydrogen"
    provider.name = "gemini-4-hydrogen"

    service = InteractiveAIService(provider=provider)
    ctx = service.analyze_and_create_context(
        image_bytes=_make_sample_png(),
        mime_type="image/png",
        filename="pen.png",
        object_hint="Ballpoint Pen",
    )
    assert ctx.last_interaction_id == "int_1"
    assert calls[0]["model"] == "gemini-4-hydrogen"
    assert calls[0]["input"][1]["type"] == "image"

    ask_res = service.ask(
        session_id=ctx.session_id,
        question="How does the Click Spring work?",
    )
    assert ask_res.interaction_id == "int_2"
    assert calls[1]["previous_interaction_id"] == "int_1"
    assert "system_instruction" in calls[1]
    assert calls[1]["response_format"]["mime_type"] == "application/json"

    cmp_res = service.compare_components(
        session_id=ctx.session_id,
        component_a="Tungsten Carbide Ball",
        component_b="Click Spring",
    )
    assert cmp_res.interaction_id == "int_3"
    assert calls[2]["previous_interaction_id"] == "int_2"
    assert service.get_context(ctx.session_id).last_interaction_id == "int_3"
    assert isinstance(LocalInteractiveAIProvider(), LocalInteractiveAIProvider)


def test_settings_loads_gemini_key_from_env_file(tmp_path: Path) -> None:
    env_file = tmp_path / ".env"
    env_file.write_text(
        "GEMINI_API_KEY=test-key-123\nGEMINI_MODEL=gemini-4-argon\n",
        encoding="utf-8",
    )
    loaded = Settings(_env_file=env_file)
    assert loaded.gemini_api_key == "test-key-123"
    assert loaded.gemini_model == "gemini-4-argon"


def test_frontend_object_analysis_keys_compare_chat_and_clear_flow() -> None:
    frontend_payload = {
        "object_id": "desk_fan",
        "object_name": "Oscillating Electric Desk Fan",
        "category": "Home Appliance • Electromechanical",
        "difficulty_level": "Beginner",
        "summary": "A tabletop fan turning electricity into airflow.",
        "plain_english_intro": "An electric motor spinning angled blades inside a safety cage.",
        "identification_confidence": "High",
        "identification_confidence_pct": 96,
        "components": [
            {
                "id": "fan_blades",
                "name": "Angled Fan Blades",
                "icon": ":material/mode_fan:",
                "short_tag": "Air Pusher",
                "visibility": "visible",
                "confidence": "High",
                "confidence_pct": 97,
                "difficulty": "Beginner",
                "plain_english": "Tilted paddles that scoop and push room air forward.",
                "analogy": "Like tiny airplane wings spinning in a circle.",
                "purpose": "Accelerates still room air into a cooling breeze.",
                "working_principle": "Tilted blades push air forward as they spin.",
                "likely_materials": ["ABS Plastic", "Polypropylene"],
                "material_notes": "Light molded plastic.",
                "uncertainty_note": "Visible through the front cage.",
            },
            {
                "id": "motor_windings",
                "name": "Electric Motor & Copper Coils",
                "icon": ":material/electric_bolt:",
                "short_tag": "Hidden Powerhouse",
                "visibility": "inferred",
                "confidence": "Medium",
                "confidence_pct": 78,
                "difficulty": "Intermediate",
                "plain_english": "Hidden engine that turns electricity into spinning force.",
                "analogy": "Like invisible magnetic hands pushing a merry-go-round.",
                "purpose": "Spins the central metal shaft connected to the fan blades.",
                "working_principle": "Copper coils create a rotating magnetic field.",
                "likely_materials": ["Copper Wire", "Silicon Steel Core"],
                "material_notes": "Compact AC induction motor.",
                "uncertainty_note": "Hidden inside the rear cover.",
            },
        ],
        "working_steps": [
            {
                "step_number": 1,
                "title": "Magnets Spin the Hidden Motor Shaft",
                "description": "Electricity creates rotating magnetic fields in copper coils.",
                "analogy": "Like one magnet chasing another in a circle.",
                "student_takeaway": "Electricity becomes spinning motion.",
                "energy_flow": "Electricity -> Spinning Shaft",
                "involved_component_ids": ["motor_windings", "fan_blades"],
            }
        ],
        "starter_questions": ["Why are fan blades tilted instead of flat?"],
    }

    status_resp = client.get("/api/v1/ai/status")
    assert status_resp.status_code == 200
    assert status_resp.json()["live_ai_connected"] is False

    ctx_resp = client.post("/api/v1/ai/context", json=frontend_payload)
    assert ctx_resp.status_code == 201
    session_id = ctx_resp.json()["session_id"]

    # Ask using selected_component_id and frontend-style "breaks" question
    ask_break = client.post(
        "/api/v1/ai/ask",
        json={
            "session_id": session_id,
            "selected_component_id": "fan_blades",
            "question": "What happens if it breaks?",
            "chat_history": [],
        },
    )
    assert ask_break.status_code == 200
    break_body = ask_break.json()
    assert break_body["used_live_ai"] is False
    assert "Angled Fan Blades" in break_body["answer"]
    assert "Step 1" in break_body["answer"]
    assert break_body["reply_markdown"] == break_body["answer"]

    # Ask using "like I'm 12" student prompt
    ask_eli5 = client.post(
        "/api/v1/ai/ask",
        json={
            "session_id": session_id,
            "question": "Explain how Oscillating Electric Desk Fan works like I'm 12",
        },
    )
    assert ask_eli5.status_code == 200
    assert "Magnets Spin the Hidden Motor Shaft" in ask_eli5.json()["answer"]

    # Compare using frontend left_id / right_id keys
    cmp_resp = client.post(
        "/api/v1/ai/compare",
        json={
            "session_id": session_id,
            "left_id": "fan_blades",
            "right_id": "motor_windings",
        },
    )
    assert cmp_resp.status_code == 200
    cmp_body = cmp_resp.json()
    assert cmp_body["component_a_id"] == "fan_blades"
    assert cmp_body["component_b_id"] == "motor_windings"
    assert "visible on the outside" in cmp_body["main_difference"]
    assert len(cmp_body["comparison_rows"]) == 6

    # Clear Chat button clears conversation turns while keeping the analysis context
    clear_resp = client.post(f"/api/v1/ai/context/{session_id}/clear-chat")
    assert clear_resp.status_code == 200
    assert clear_resp.json() == {"session_id": session_id, "cleared": True, "turn_count": 1}

    list_resp = client.get("/api/v1/ai/contexts")
    assert list_resp.status_code == 200
    assert len(list_resp.json()) >= 1
