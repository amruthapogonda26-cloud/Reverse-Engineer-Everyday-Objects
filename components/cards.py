"""Clean, easy-to-scan component cards and detail inspector."""

from __future__ import annotations

import html

import streamlit as st

from components.confidence import classify_confidence, render_confidence_pill
from data.mock_objects import ComponentItem, ObjectAnalysis
from utils.state import select_component


def render_visibility_badges(comp: ComponentItem, *, show_reason: bool = False) -> None:
    """Render standardized visibility and confidence pills."""
    render_confidence_pill(comp, show_reason=show_reason)


def render_component_cards_grid(
    components: list[ComponentItem],
    selected_id: str,
    *,
    columns_per_row: int = 2,
    key_prefix: str = "comp_card",
) -> str | None:
    """Display uncluttered component cards with single-click selection."""
    clicked_id: str | None = None
    for idx in range(0, len(components), columns_per_row):
        row_items = components[idx : idx + columns_per_row]
        cols = st.columns(columns_per_row, gap="medium")
        for col, comp in zip(cols, row_items):
            is_selected = comp.id == selected_id
            card_key = (
                f"active_card_{key_prefix}_{comp.id}"
                if is_selected
                else f"idle_card_{key_prefix}_{comp.id}"
            )
            vis_label = "Visible" if comp.visibility == "visible" else "Hidden inside"
            conf_meta = classify_confidence(comp.confidence, comp.confidence_pct, comp.visibility)
            with col:
                with st.container(border=True, key=card_key):
                    st.markdown(f"**{comp.icon} {comp.name}**")
                    st.caption(f"{vis_label} • {conf_meta.tier_label} ({comp.confidence_pct}%)")
                    st.write(comp.plain_english)

                    btn_label = "Viewing" if is_selected else "View Details"
                    btn_type = "primary" if is_selected else "secondary"
                    if st.button(
                        btn_label,
                        key=f"{key_prefix}_{comp.id}",
                        type=btn_type,
                        on_click=select_component,
                        args=(comp.id,),
                        width="stretch",
                    ):
                        clicked_id = comp.id
    return clicked_id


def render_component_inspector(analysis: ObjectAnalysis, selected_id: str) -> None:
    """Render a clean, plain-English detail card for the selected part."""
    comp = next((c for c in analysis.components if c.id == selected_id), analysis.components[0])

    with st.container(border=True, key="selected_inspector"):
        st.subheader(f"{comp.icon} {comp.name}")
        render_confidence_pill(comp, show_reason=True)

        st.html(
            f"""
            <div class="re-plain-box">
              <strong>What it does:</strong> {html.escape(comp.purpose)}
            </div>
            <div class="re-analogy-box">
              <strong>Think of this like...</strong> {html.escape(comp.analogy)}
            </div>
            """
        )

        st.markdown(f"**How it works:** {comp.working_principle}")
        st.markdown(f"**Likely material:** {', '.join(comp.likely_materials)}")
        st.caption(comp.material_notes)

        if comp.visibility == "inferred":
            st.caption(f":material/psychology: **Note:** {comp.uncertainty_note}")
        else:
            st.caption(f":material/visibility: **Note:** {comp.uncertainty_note}")
