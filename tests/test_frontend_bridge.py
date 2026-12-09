"""End-to-end integration tests between frontend/services/backend_client.py and app.main."""

from __future__ import annotations

import io
import sys
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw

import app.api.routes as routes_module
from app.main import app
from app.services.interactive_ai import InteractiveAIService, LocalInteractiveAIProvider

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"
if str(FRONTEND_DIR) not in sys.path:
    sys.path.insert(0, str(FRONTEND_DIR))

from data.mock_objects import get_demo_objects  # noqa: E402
from services import backend_client  # noqa: E402

client = TestClient(app)


@pytest.fixture(autouse=True)
def _wire_client_and_offline_ai(monkeypatch: pytest.MonkeyPatch) -> None:
    local_service = InteractiveAIService(provider=LocalInteractiveAIProvider())
    monkeypatch.setattr(routes_module, "_interactive_ai", local_service)
    monkeypatch.setattr(backend_client, "OFFLINE_DEMO", False)

    def _fake_get(url: str, **kwargs: Any) -> Any:
        path = url.replace(backend_client.BACKEND_URL, "")
        return client.get(path)

    def _fake_post(url: str, **kwargs: Any) -> Any:
        path = url.replace(backend_client.BACKEND_URL, "")
        kwargs.pop("timeout", None)
        return client.post(path, **kwargs)

    monkeypatch.setattr(backend_client.httpx, "get", _fake_get)
    monkeypatch.setattr(backend_client.httpx, "post", _fake_post)


def _sample_png() -> bytes:
    img = Image.new("RGB", (80, 80), color=(15, 15, 15))
    ImageDraw.Draw(img).rectangle([20, 20, 60, 60], fill=(240, 240, 240))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def test_frontend_client_roundtrip_with_fastapi_backend() -> None:
    status = backend_client.check_backend_status()
    assert status is not None
    assert "provider" in status

    analyzed = backend_client.analyze_image_with_backend(
        image_bytes=_sample_png(),
        filename="desk_fan.png",
        mime_type="image/png",
    )
    assert analyzed is not None
    obj, session_id, used_live_ai = analyzed
    assert obj.object_name == "Desk Fan"
    assert len(obj.components) >= 1
    assert used_live_ai is False

    # Use a rich built-in demo object to test Ask AI + Compare + Clear Chat
    fan = get_demo_objects()["desk_fan"]
    answer_res = backend_client.ask_backend_question(
        analysis=fan,
        selected_comp=fan.components[0],
        chat_history=[],
        question="What happens if it breaks?",
    )
    assert answer_res is not None
    answer_md, _, fan_session_id = answer_res
    assert fan.components[0].name in answer_md

    cmp_res = backend_client.compare_parts_with_backend(
        analysis=fan,
        left_id=fan.components[0].id,
        right_id=fan.components[4].id,
        session_id=fan_session_id,
    )
    assert cmp_res is not None
    assert cmp_res["component_a_id"] == fan.components[0].id
    assert cmp_res["component_b_id"] == fan.components[4].id
    assert len(cmp_res["comparison_rows"]) == 6

    assert backend_client.clear_backend_chat(session_id) is True
