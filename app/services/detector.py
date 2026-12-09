"""Object detection and safe static model-artifact inspection services."""

from __future__ import annotations

import hashlib
import io
import json
import struct
import zipfile
from abc import ABC, abstractmethod
from collections import deque
from pathlib import Path
from typing import Any

from PIL import Image, ImageChops, ImageOps, UnidentifiedImageError

from app.models.schemas import (
    BoundingBox,
    Detection,
    DetectionResponse,
    ImageMetadata,
    ModelInspectionResult,
)

SUPPORTED_IMAGE_FORMATS = ["PNG", "JPEG", "WEBP", "BMP", "TIFF"]
SUPPORTED_MODEL_FORMATS = ["safetensors", "pytorch-zip", "tflite", "onnx", "json-config"]


class InvalidImageError(ValueError):
    """Raised when uploaded bytes cannot be decoded as an image."""


class BaseDetector(ABC):
    """Abstract interface for pluggable object detection backends."""

    name: str

    @abstractmethod
    def detect(
        self,
        image: Image.Image,
        filename: str,
        confidence_threshold: float,
    ) -> DetectionResponse:
        """Run object detection on an RGB PIL image."""


class HeuristicRegionDetector(BaseDetector):
    """Lightweight connected-component region detector powered by Pillow.

    Provides deterministic out-of-the-box bounding-box detection without external
    ML weights and serves as the default backend until replaced with ONNX/YOLO.
    """

    name = "heuristic-region-v1"

    def detect(
        self,
        image: Image.Image,
        filename: str,
        confidence_threshold: float,
    ) -> DetectionResponse:
        rgb = image.convert("RGB")
        width, height = rgb.size
        grayscale = ImageOps.grayscale(rgb)

        # Estimate background luminance from border pixels and find foreground contrast.
        bg_level = _estimate_border_luminance(grayscale)
        bg_image = Image.new("L", grayscale.size, color=bg_level)
        diff = ImageChops.difference(grayscale, bg_image)

        # Downscale for fast connected-component grouping, then scale boxes back up.
        scale = min(1.0, 128.0 / max(width, height))
        grid_w = max(1, int(round(width * scale)))
        grid_h = max(1, int(round(height * scale)))
        small = diff.resize((grid_w, grid_h), Image.Resampling.BILINEAR)

        detections = _extract_components(
            small=small,
            orig_w=width,
            orig_h=height,
            confidence_threshold=confidence_threshold,
        )

        return DetectionResponse(
            backend=self.name,
            confidence_threshold=confidence_threshold,
            image=ImageMetadata(
                filename=filename,
                width=width,
                height=height,
                mode=image.mode,
                format=image.format,
            ),
            count=len(detections),
            detections=detections,
        )


def _estimate_border_luminance(gray: Image.Image) -> int:
    """Return median luminance across the image's outer border pixels."""
    w, h = gray.size
    pixels = gray.load()
    samples: list[int] = []
    for x in range(w):
        samples.append(pixels[x, 0])
        samples.append(pixels[x, h - 1])
    for y in range(1, h - 1):
        samples.append(pixels[0, y])
        samples.append(pixels[w - 1, y])
    if not samples:
        return 0
    samples.sort()
    return int(samples[len(samples) // 2])


def _extract_components(
    small: Image.Image,
    orig_w: int,
    orig_h: int,
    confidence_threshold: float,
) -> list[Detection]:
    """Find foreground components in a downscaled difference map."""
    grid_w, grid_h = small.size
    pixels = small.load()
    visited = [[False] * grid_w for _ in range(grid_h)]
    scale_x = orig_w / grid_w
    scale_y = orig_h / grid_h
    total_area = float(orig_w * orig_h)
    active_threshold = 24  # Minimum luminance delta to count as foreground.

    detections: list[Detection] = []
    for sy in range(grid_h):
        for sx in range(grid_w):
            if visited[sy][sx] or pixels[sx, sy] < active_threshold:
                continue

            queue: deque[tuple[int, int]] = deque([(sx, sy)])
            visited[sy][sx] = True
            min_x = max_x = sx
            min_y = max_y = sy
            peak_diff = 0
            cell_count = 0

            while queue:
                cx, cy = queue.popleft()
                val = pixels[cx, cy]
                peak_diff = max(peak_diff, val)
                cell_count += 1
                min_x = min(min_x, cx)
                max_x = max(max_x, cx)
                min_y = min(min_y, cy)
                max_y = max(max_y, cy)

                for nx, ny in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
                    if 0 <= nx < grid_w and 0 <= ny < grid_h and not visited[ny][nx]:
                        if pixels[nx, ny] >= active_threshold:
                            visited[ny][nx] = True
                            queue.append((nx, ny))

            if cell_count < 2:
                continue

            x1 = max(0, int(min_x * scale_x))
            y1 = max(0, int(min_y * scale_y))
            x2 = min(orig_w, int((max_x + 1) * scale_x))
            y2 = min(orig_h, int((max_y + 1) * scale_y))
            area_ratio = min(1.0, ((x2 - x1) * (y2 - y1)) / total_area)
            confidence = round(min(1.0, peak_diff / 255.0), 4)

            if confidence < confidence_threshold:
                continue

            detections.append(
                Detection(
                    label="foreground_object",
                    confidence=confidence,
                    bbox=BoundingBox(x1=x1, y1=y1, x2=x2, y2=y2),
                    area_ratio=round(area_ratio, 4),
                )
            )

    detections.sort(key=lambda item: item.confidence, reverse=True)
    return detections


def decode_image(data: bytes) -> Image.Image:
    """Decode raw image bytes safely via Pillow."""
    try:
        image = Image.open(io.BytesIO(data))
        image.load()
        return image
    except (UnidentifiedImageError, OSError) as exc:
        raise InvalidImageError("Uploaded file is not a valid supported image.") from exc


def inspect_model_bytes(filename: str, data: bytes) -> ModelInspectionResult:
    """Inspect a model file's container and metadata without executing code."""
    sha256 = hashlib.sha256(data).hexdigest()
    suffix = Path(filename).suffix.lower()
    detected_format, details = _identify_model_container(suffix, data)
    return ModelInspectionResult(
        filename=filename,
        size_bytes=len(data),
        sha256=sha256,
        detected_format=detected_format,
        details=details,
    )


def _identify_model_container(suffix: str, data: bytes) -> tuple[str, dict[str, Any]]:
    """Inspect magic bytes and safe headers for common ML artifact formats."""
    if len(data) >= 8 and suffix == ".safetensors":
        return _inspect_safetensors(data)

    if len(data) >= 8 and data[4:8] == b"TFL3":
        return "tflite", {"identifier": "TFL3"}

    if len(data) >= 4 and data[:4] == b"PK\x03\x04":
        return _inspect_zip_archive(data)

    if suffix == ".json":
        try:
            parsed = json.loads(data.decode("utf-8"))
            if isinstance(parsed, dict):
                return "json-config", {"top_level_keys": sorted(parsed.keys())[:50]}
            return "json-config", {"json_type": type(parsed).__name__}
        except (UnicodeDecodeError, json.JSONDecodeError):
            pass

    if suffix == ".onnx" and len(data) > 0:
        return "onnx", {"header_hex": data[:8].hex()}

    return "unknown", {"extension": suffix or None, "header_hex": data[:16].hex()}


def _inspect_safetensors(data: bytes) -> tuple[str, dict[str, Any]]:
    """Parse the JSON tensor header of a .safetensors file safely."""
    header_len = struct.unpack("<Q", data[:8])[0]
    if header_len <= 0 or 8 + header_len > len(data):
        return "safetensors", {"valid_header": False}
    try:
        header = json.loads(data[8 : 8 + header_len].decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return "safetensors", {"valid_header": False}

    metadata = header.get("__metadata__", {})
    tensor_names = [k for k in header.keys() if k != "__metadata__"]
    return "safetensors", {
        "valid_header": True,
        "tensor_count": len(tensor_names),
        "sample_tensors": tensor_names[:20],
        "metadata": metadata if isinstance(metadata, dict) else {},
    }


def _inspect_zip_archive(data: bytes) -> tuple[str, dict[str, Any]]:
    """Inspect ZIP-based model archives (e.g., PyTorch .pt/.pth) safely."""
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            names = zf.namelist()
        is_pytorch = any(name.endswith(("data.pkl", "version")) for name in names)
        fmt = "pytorch-zip" if is_pytorch else "zip-archive"
        return fmt, {"entry_count": len(names), "entries": names[:30]}
    except zipfile.BadZipFile:
        return "unknown", {"corrupt_zip": True}
