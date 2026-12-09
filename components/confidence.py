"""Reusable, beginner-friendly Confidence Label component and helpers."""

from __future__ import annotations

import html
from dataclasses import dataclass

import streamlit as st

from data.mock_objects import ComponentItem, ConfidenceType, VisibilityType


@dataclass(frozen=True)
class ConfidenceMeta:
    """Visual and plain-English presentation metadata for a confidence tier."""

    tier_label: str
    css_class: str
    badge_color: str
    icon: str
    reason: str


def classify_confidence(
    confidence: ConfidenceType,
    confidence_pct: int,
    visibility: VisibilityType,
) -> ConfidenceMeta:
    """Translate raw confidence level/score into student-friendly visual metadata."""
    if confidence == "High" or confidence_pct >= 85:
        reason = (
            "Directly visible in the photograph with clear structural cues."
            if visibility == "visible"
            else "Strongly supported by standard engineering designs for this device."
        )
        return ConfidenceMeta(
            tier_label="High Confidence",
            css_class="re-conf-high",
            badge_color="green",
            icon=":material/verified:",
            reason=reason,
        )

    if confidence == "Medium" or confidence_pct >= 65:
        reason = (
            "Partially obstructed or surface finish makes exact material harder to verify."
            if visibility == "visible"
            else "Hidden inside the casing—inferred from how similar devices are usually built."
        )
        return ConfidenceMeta(
            tier_label="Moderate • Estimated",
            css_class="re-conf-medium",
            badge_color="orange",
            icon=":material/tune:",
            reason=reason,
        )

    reason = (
        "Uncertain from a single photo—physical or internal inspection would confirm this part."
        if visibility == "inferred"
        else "Low visual clarity in this angle; treat as a tentative identification."
    )
    return ConfidenceMeta(
        tier_label="Speculative • Needs Inspection",
        css_class="re-conf-low",
        badge_color="violet",
        icon=":material/help:",
        reason=reason,
    )


def render_confidence_pill(comp: ComponentItem, *, show_reason: bool = False) -> ConfidenceMeta:
    """Render a color-coded confidence pill with tooltip and optional plain-English reason."""
    meta = classify_confidence(comp.confidence, comp.confidence_pct, comp.visibility)
    safe_tooltip = html.escape(meta.reason)
    safe_label = html.escape(f"{meta.tier_label} ({comp.confidence_pct}%)")

    vis_class = "re-vis-pill" if comp.visibility == "visible" else "re-inf-pill"
    vis_text = "Visible in Photo" if comp.visibility == "visible" else "Inferred (Hidden Inside)"
    vis_tip = (
        "Directly observed in the uploaded photograph."
        if comp.visibility == "visible"
        else "Hidden behind an enclosure—cannot be directly seen in the photo."
    )

    st.html(
        f"""
        <div class="re-badge-strip">
          <span class="re-pill {vis_class}" title="{html.escape(vis_tip)}">{vis_text}</span>
          <span class="re-pill {meta.css_class}" title="{safe_tooltip}">{safe_label}</span>
          <span class="re-pill re-diff-pill" title="Suggested learning difficulty">{html.escape(comp.difficulty)}</span>
        </div>
        """
    )
    if show_reason:
        st.caption(f":material/info: **Why this confidence?** {meta.reason}")
    return meta
