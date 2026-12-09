"""Pillow-based image validation, normalization, and metadata extraction."""

from __future__ import annotations

import io
from typing import Any

from PIL import Image, ImageOps, UnidentifiedImageError

ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png", "webp"}
MAX_FILE_SIZE_MB = 15
MAX_PREVIEW_DIM = 1400


def validate_and_process_image(
    uploaded_file: Any,
) -> tuple[bytes | None, dict[str, Any] | None, str | None]:
    """Validate an uploaded Streamlit file and return normalized PNG/JPEG bytes + metadata.

    Returns ``(image_bytes, metadata_dict, error_message)``.
    """
    if uploaded_file is None:
        return None, None, "No file selected. Please choose a JPG, JPEG, PNG, or WEBP image."

    filename = getattr(uploaded_file, "name", "uploaded_image")
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext not in ALLOWED_EXTENSIONS:
        return (
            None,
            None,
            f"Unsupported file type '.{ext or 'unknown'}'. Please upload a JPG, JPEG, PNG, or WEBP image.",
        )

    raw_bytes = uploaded_file.getvalue()
    if not raw_bytes:
        return None, None, "The uploaded file is empty (0 bytes). Please choose a valid image."

    size_bytes = len(raw_bytes)
    if size_bytes > MAX_FILE_SIZE_MB * 1024 * 1024:
        return (
            None,
            None,
            f"File is too large ({size_bytes / (1024 * 1024):.1f} MB). Maximum supported size is {MAX_FILE_SIZE_MB} MB.",
        )

    try:
        # First verify file integrity
        with Image.open(io.BytesIO(raw_bytes)) as probe:
            probe.verify()

        # Re-open for orientation fix and optional downscaling
        with Image.open(io.BytesIO(raw_bytes)) as img:
            original_format = (img.format or ext).upper()
            normalized = ImageOps.exif_transpose(img)
            if normalized.mode not in ("RGB", "RGBA"):
                normalized = normalized.convert("RGB")

            orig_w, orig_h = normalized.size
            if max(orig_w, orig_h) > MAX_PREVIEW_DIM:
                normalized.thumbnail((MAX_PREVIEW_DIM, MAX_PREVIEW_DIM), Image.Resampling.LANCZOS)

            out_buf = io.BytesIO()
            save_fmt = "PNG" if normalized.mode == "RGBA" else "JPEG"
            normalized.save(out_buf, format=save_fmt, quality=92)
            processed_bytes = out_buf.getvalue()

            metadata = {
                "filename": filename,
                "format": original_format,
                "width": orig_w,
                "height": orig_h,
                "mode": normalized.mode,
                "size_kb": round(size_bytes / 1024.0, 1),
            }
            return processed_bytes, metadata, None

    except (UnidentifiedImageError, OSError, ValueError) as exc:
        return (
            None,
            None,
            f"Could not read '{filename}' as a valid image ({exc}). Please try another file.",
        )
