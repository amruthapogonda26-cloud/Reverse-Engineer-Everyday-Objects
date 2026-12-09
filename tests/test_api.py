"""Integration tests for the Reverse Engine Object Detector API."""

import io
import json
import struct
import zipfile

from fastapi.testclient import TestClient
from PIL import Image, ImageDraw

from app.main import app

client = TestClient(app)


def _make_sample_png() -> bytes:
    """Create a 120x120 PNG with a bright square on a dark background."""
    img = Image.new("RGB", (120, 120), color=(10, 10, 10))
    draw = ImageDraw.Draw(img)
    draw.rectangle([30, 30, 80, 80], fill=(245, 245, 245))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def test_health_check() -> None:
    resp = client.get("/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["detector_backend"] == "heuristic-region-v1"


def test_supported_formats() -> None:
    resp = client.get("/api/v1/supported-formats")
    assert resp.status_code == 200
    body = resp.json()
    assert "PNG" in body["image_formats"]
    assert "safetensors" in body["model_formats"]


def test_detect_objects_finds_foreground_region() -> None:
    png_bytes = _make_sample_png()
    resp = client.post(
        "/api/v1/detect",
        files={"file": ("sample.png", png_bytes, "image/png")},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["count"] >= 1
    assert body["image"]["width"] == 120
    assert body["image"]["height"] == 120
    top = body["detections"][0]
    assert top["label"] == "foreground_object"
    assert top["confidence"] > 0.5
    assert top["bbox"]["x1"] <= 35
    assert top["bbox"]["x2"] >= 75


def test_detect_rejects_invalid_and_empty_uploads() -> None:
    bad_resp = client.post(
        "/api/v1/detect",
        files={"file": ("bad.png", b"not-an-image", "image/png")},
    )
    assert bad_resp.status_code == 400

    empty_resp = client.post(
        "/api/v1/detect",
        files={"file": ("empty.png", b"", "image/png")},
    )
    assert empty_resp.status_code == 400


def test_inspect_safetensors_and_pytorch_zip_and_json() -> None:
    header = json.dumps(
        {
            "__metadata__": {"format": "pt"},
            "backbone.weight": {"dtype": "F16", "shape": [64, 3, 3, 3], "data_offsets": [0, 4]},
        }
    ).encode("utf-8")
    safetensors_bytes = struct.pack("<Q", len(header)) + header + b"\x00\x00\x00\x00"

    st_resp = client.post(
        "/api/v1/inspect-model",
        files={"file": ("detector.safetensors", safetensors_bytes, "application/octet-stream")},
    )
    assert st_resp.status_code == 200
    st_body = st_resp.json()
    assert st_body["detected_format"] == "safetensors"
    assert st_body["details"]["valid_header"] is True
    assert st_body["details"]["tensor_count"] == 1

    zip_buf = io.BytesIO()
    with zipfile.ZipFile(zip_buf, "w") as zf:
        zf.writestr("archive/data.pkl", b"placeholder")
        zf.writestr("archive/version", b"3")
    pt_resp = client.post(
        "/api/v1/inspect-model",
        files={"file": ("weights.pt", zip_buf.getvalue(), "application/octet-stream")},
    )
    assert pt_resp.status_code == 200
    assert pt_resp.json()["detected_format"] == "pytorch-zip"

    json_resp = client.post(
        "/api/v1/inspect-model",
        files={"file": ("config.json", b'{"num_classes": 80, "arch": "yolo"}', "application/json")},
    )
    assert json_resp.status_code == 200
    assert json_resp.json()["detected_format"] == "json-config"
    assert json_resp.json()["details"]["top_level_keys"] == ["arch", "num_classes"]
