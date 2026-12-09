"""Clean, beginner-friendly tabs for exploring Parts, How It Works, Compare, and Chat."""

from __future__ import annotations

import html

import streamlit as st

from components.cards import render_component_cards_grid, render_component_inspector
from components.confidence import classify_confidence, render_confidence_pill
from data.mock_objects import ComponentItem, ObjectAnalysis
from services.ai_chat_bridge import (
    ask_object_question,
    build_dynamic_starter_questions,
    is_live_ai_connected,
)
from utils.state import (
    analysis_result_to_object_analysis,
    get_active_step_index,
    set_active_step_index,
)


def _resolve_active_analysis(fallback: ObjectAnalysis) -> ObjectAnalysis:
    """Always derive tab views from st.session_state['analysis_result'] when present."""
    raw = st.session_state.get("analysis_result")
    if isinstance(raw, dict) and raw.get("parts"):
        return analysis_result_to_object_analysis(raw)
    return fallback


def render_parts_tab(analysis: ObjectAnalysis) -> None:
    """Tab 1: Clean clickable parts grid on the left, plain-English details on the right."""
    analysis = _resolve_active_analysis(analysis)
    filter_choice = st.segmented_control(
        "Show parts",
        options=["All", "Visible in Photo", "Hidden Inside"],
        default="All",
        key=f"parts_filter_{analysis.object_id}",
        label_visibility="collapsed",
    )

    filtered = analysis.components
    if filter_choice == "Visible in Photo":
        filtered = [c for c in filtered if c.visibility == "visible"]
    elif filter_choice == "Hidden Inside":
        filtered = [c for c in filtered if c.visibility == "inferred"]

    if not filtered:
        st.info("No parts match that filter.")
        return

    if st.session_state.selected_component_id not in {c.id for c in filtered}:
        st.session_state.selected_component_id = filtered[0].id

    grid_col, detail_col = st.columns([1.25, 1.0], gap="large")
    with grid_col:
        render_component_cards_grid(
            filtered,
            st.session_state.selected_component_id,
            columns_per_row=2,
            key_prefix="exp_card",
        )
    with detail_col:
        render_component_inspector(analysis, st.session_state.selected_component_id)


def render_steps_tab(analysis: ObjectAnalysis) -> None:
    """Tab 2: Simple one-step-at-a-time walkthrough with Previous and Next buttons."""
    analysis = _resolve_active_analysis(analysis)
    steps = analysis.working_steps
    if not steps:
        st.info("No working steps available for this object.")
        return

    total = len(steps)
    idx = get_active_step_index(total)
    step = steps[idx]

    st.progress((idx + 1) / total, text=f"Step {step.step_number} of {total}")

    step_labels = [f"Step {s.step_number}" for s in steps]
    jump_key = f"wp_step_jump_{st.session_state.active_history_id}"
    st.session_state[jump_key] = step_labels[idx]

    def _on_jump() -> None:
        chosen = st.session_state.get(jump_key)
        if chosen in step_labels:
            set_active_step_index(step_labels.index(chosen), total)

    st.segmented_control(
        "Jump to step",
        options=step_labels,
        key=jump_key,
        on_change=_on_jump,
        label_visibility="collapsed",
    )

    st.html(
        f"""
        <div class="re-step-banner">
          <div class="re-hero-eyebrow">Step {step.step_number} of {total}</div>
          <h3 style="margin: 0.25rem 0 0.55rem 0; color: #F8FAFC;">{html.escape(step.title)}</h3>
          <p style="margin: 0 0 0.8rem 0; font-size: 1.02rem; line-height: 1.58; color: #E2E8F0;">
            {html.escape(step.description)}
          </p>
          <div class="re-analogy-box">
            <strong>Think of this like...</strong> {html.escape(step.analogy)}
          </div>
          <div class="re-plain-box">
            <strong>Key takeaway:</strong> {html.escape(step.student_takeaway)}
          </div>
        </div>
        """
    )

    st.space("small")
    prev_col, _, next_col = st.columns([1, 1.5, 1], gap="medium")
    with prev_col:
        st.button(
            "Previous",
            icon=":material/arrow_back:",
            disabled=(idx == 0),
            key="wp_prev_btn",
            on_click=set_active_step_index,
            args=(idx - 1, total),
            width="stretch",
        )
    with next_col:
        st.button(
            "Next",
            icon=":material/arrow_forward:",
            type="primary",
            disabled=(idx == total - 1),
            key="wp_next_btn",
            on_click=set_active_step_index,
            args=(idx + 1, total),
            width="stretch",
        )


def _simple_difference(a: ComponentItem, b: ComponentItem) -> str:
    if a.visibility != b.visibility:
        vis = a if a.visibility == "visible" else b
        hid = b if a.visibility == "visible" else a
        return (
            f"<strong>{html.escape(vis.name)}</strong> is visible on the outside, while "
            f"<strong>{html.escape(hid.name)}</strong> is hidden inside."
        )
    return (
        f"<strong>{html.escape(a.name)}</strong> focuses on <em>{html.escape(a.short_tag.lower())}</em>, "
        f"while <strong>{html.escape(b.name)}</strong> handles <em>{html.escape(b.short_tag.lower())}</em>."
    )


def render_compare_tab(analysis: ObjectAnalysis) -> None:
    """Tab 3: Simple side-by-side comparison of any two parts."""
    analysis = _resolve_active_analysis(analysis)
    components = analysis.components
    if len(components) < 2:
        st.info("At least two parts are needed to compare.")
        return

    id_to_comp = {c.id: c for c in components}
    comp_ids = [c.id for c in components]

    if st.session_state.compare_left_id not in id_to_comp:
        st.session_state.compare_left_id = comp_ids[0]
    if st.session_state.compare_right_id not in id_to_comp:
        st.session_state.compare_right_id = comp_ids[1]

    left_key = f"cmp_select_left_{st.session_state.active_history_id}"
    right_key = f"cmp_select_right_{st.session_state.active_history_id}"
    st.session_state[left_key] = st.session_state.compare_left_id
    st.session_state[right_key] = st.session_state.compare_right_id

    def _sync_left() -> None:
        st.session_state.compare_left_id = st.session_state[left_key]

    def _sync_right() -> None:
        st.session_state.compare_right_id = st.session_state[right_key]

    def _swap() -> None:
        st.session_state.compare_left_id, st.session_state.compare_right_id = (
            st.session_state.compare_right_id,
            st.session_state.compare_left_id,
        )

    c1, c_swap, c2 = st.columns([2.2, 0.7, 2.2], vertical_alignment="bottom")
    with c1:
        left_id = st.selectbox(
            "Part A",
            options=comp_ids,
            format_func=lambda cid: id_to_comp[cid].name,
            key=left_key,
            on_change=_sync_left,
        )
    with c_swap:
        st.button(
            "Swap",
            icon=":material/swap_horiz:",
            key="cmp_swap_btn",
            on_click=_swap,
            width="stretch",
        )
    with c2:
        right_id = st.selectbox(
            "Part B",
            options=comp_ids,
            format_func=lambda cid: id_to_comp[cid].name,
            key=right_key,
            on_change=_sync_right,
        )

    if left_id is None or right_id is None or left_id not in id_to_comp or right_id not in id_to_comp:
        st.info("Choose two parts above to compare them.")
        return

    if left_id == right_id:
        st.warning("You picked the same part twice. Please choose two different parts.", icon=":material/warning:")
        other_id = next((cid for cid in comp_ids if cid != left_id), comp_ids[0])
        if st.button(f"Pick {id_to_comp[other_id].name} instead", type="primary", key="cmp_fix_dup_btn"):
            st.session_state.compare_right_id = other_id
            st.rerun()
        return

    comp_a = id_to_comp[left_id]
    comp_b = id_to_comp[right_id]

    st.html(
        f'<div class="re-takeaway-card"><strong>Main difference:</strong> {_simple_difference(comp_a, comp_b)}</div>'
    )

    meta_a = classify_confidence(comp_a.confidence, comp_a.confidence_pct, comp_a.visibility)
    meta_b = classify_confidence(comp_b.confidence, comp_b.confidence_pct, comp_b.visibility)
    rows = [
        ("Can we see it?", "Visible in photo" if comp_a.visibility == "visible" else "Hidden inside", "Visible in photo" if comp_b.visibility == "visible" else "Hidden inside"),
        ("Confidence", f"{meta_a.tier_label} ({comp_a.confidence_pct}%)", f"{meta_b.tier_label} ({comp_b.confidence_pct}%)"),
        ("What it does", comp_a.plain_english, comp_b.plain_english),
        ("Think of it like", comp_a.analogy, comp_b.analogy),
        ("Likely material", ", ".join(comp_a.likely_materials), ", ".join(comp_b.likely_materials)),
    ]
    body_html = "".join(
        f"<tr><td>{html.escape(k)}</td><td>{html.escape(va)}</td><td>{html.escape(vb)}</td></tr>"
        for k, va, vb in rows
    )
    st.html(
        f"""
        <table class="re-compare-table">
          <thead>
            <tr><th>Property</th><th>{html.escape(comp_a.name)}</th><th>{html.escape(comp_b.name)}</th></tr>
          </thead>
          <tbody>{body_html}</tbody>
        </table>
        """
    )


def render_chat_tab(analysis: ObjectAnalysis) -> None:
    """Tab 4: Simple Q&A box with starter buttons and Clear button."""
    analysis = _resolve_active_analysis(analysis)
    history_id = st.session_state.active_history_id
    selected_comp = next(
        (c for c in analysis.components if c.id == st.session_state.get("selected_component_id")),
        analysis.components[0] if analysis.components else None,
    )

    chat_store: dict[str, list[dict[str, str]]] = st.session_state.chat_histories
    if history_id not in chat_store:
        chat_store[history_id] = []
    messages = chat_store[history_id]

    top_l, top_r = st.columns([3.5, 1], vertical_alignment="center")
    with top_l:
        if is_live_ai_connected():
            st.caption(":green[Live AI Q&A connected]")
        else:
            st.caption("Practice Q&A mode (demo answers based on this object's guide)")
    with top_r:
        if st.button(
            "Clear Chat",
            icon=":material/delete_sweep:",
            disabled=(len(messages) == 0),
            key="chat_clear_btn",
            width="stretch",
        ):
            chat_store[history_id] = []
            st.rerun()

    def _submit(q_text: str) -> None:
        cleaned = q_text.strip()
        if not cleaned:
            return
        messages.append({"role": "user", "content": cleaned})
        with st.spinner("Thinking..."):
            reply, _ = ask_object_question(analysis, selected_comp, messages[:-1], cleaned)
        messages.append({"role": "assistant", "content": reply})

    starters = build_dynamic_starter_questions(analysis, selected_comp)[:3]

    def _on_pick(pill_key: str) -> None:
        chosen = st.session_state.get(pill_key)
        if chosen:
            _submit(chosen)
            st.session_state[pill_key] = None

    pill_key = f"chat_starter_{history_id}" if not messages else f"chat_more_{history_id}"
    st.pills(
        "Quick questions",
        options=starters,
        label_visibility="collapsed",
        key=pill_key,
        on_change=_on_pick,
        args=(pill_key,),
    )

    chat_box = st.container(height=320, border=True)
    with chat_box:
        if not messages:
            st.caption(f"Click a question above or type your own question about **{analysis.object_name}** below.")
        else:
            for msg in messages:
                avatar = ":material/person:" if msg["role"] == "user" else ":material/smart_toy:"
                with st.chat_message(msg["role"], avatar=avatar):
                    st.markdown(msg["content"])

    if prompt := st.chat_input(f"Ask about {analysis.object_name}...", submit_mode="disable", key="chat_main_input"):
        _submit(prompt)
        st.rerun()
