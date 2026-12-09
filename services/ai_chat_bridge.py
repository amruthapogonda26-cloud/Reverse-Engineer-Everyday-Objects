"""Clean Q&A bridge connecting the Chat UI to Phase 3 AI when available,
with graceful fallback to clearly labeled, context-aware demo responses.
"""

from __future__ import annotations

import importlib
from typing import Callable

from data.mock_objects import ComponentItem, ObjectAnalysis, generate_demo_chat_response


def _find_live_ai_responder() -> Callable[..., str] | None:
    """Detect an optional Phase 3 AI service module without hard-requiring it."""
    try:
        mod = importlib.import_module("services.vision_ai")
        responder = getattr(mod, "answer_object_question", None)
        if callable(responder):
            return responder
    except ModuleNotFoundError:
        return None
    return None


def is_live_ai_connected() -> bool:
    """Return True only when a Phase 3 live AI responder module is present."""
    return _find_live_ai_responder() is not None


def build_dynamic_starter_questions(
    analysis: ObjectAnalysis,
    selected_comp: ComponentItem | None,
) -> list[str]:
    """Generate tailored one-click starter questions for the active object and part."""
    questions: list[str] = []
    if selected_comp is not None:
        first_mat = selected_comp.likely_materials[0] if selected_comp.likely_materials else "this material"
        questions.append(f"What happens if {selected_comp.name} breaks?")
        questions.append(f"Why is {selected_comp.name} made of {first_mat}?")
    questions.append(f"Explain how {analysis.object_name} works like I'm 12")
    for q in analysis.starter_questions:
        if q not in questions:
            questions.append(q)
    return questions[:5]


def _enhanced_demo_reply(
    analysis: ObjectAnalysis,
    selected_comp: ComponentItem | None,
    question: str,
) -> str:
    """Handle student-friendly Phase 6 questions on top of base mock responder."""
    q = question.lower().strip()

    if any(phrase in q for phrase in ("like i'm 12", "like im 12", "simple", "eli5", "beginner")):
        steps_plain = "\n".join(
            f"{s.step_number}. **{s.title}** — {s.student_takeaway} *({s.analogy})*"
            for s in analysis.working_steps
        )
        return (
            f"**[Simulated Demo Reply — No Live AI Connected]**\n\n"
            f"Imagine **{analysis.object_name}** as a team of simple parts working in a chain:\n\n"
            f"{analysis.plain_english_intro}\n\n"
            f"{steps_plain}"
        )

    if any(word in q for word in ("break", "fails", "fail", "damaged", "missing", "stops working")):
        target = selected_comp
        for comp in analysis.components:
            tokens = [t.lower() for t in comp.name.split() if len(t) > 3]
            if any(tok in q for tok in tokens):
                target = comp
                break
        if target is not None:
            impacted_steps = [
                f"Step {s.step_number} ({s.title})"
                for s in analysis.working_steps
                if target.id in s.involved_component_ids
            ]
            step_text = (
                f"That directly interrupts **{', '.join(impacted_steps)}**."
                if impacted_steps
                else "The overall balance, safety, or operation of the device would suffer."
            )
            return (
                f"**[Simulated Demo Reply — No Live AI Connected]**\n\n"
                f"If **{target.name}** breaks or stops working:\n\n"
                f"- **What stops happening:** It can no longer perform its main job—*{target.purpose}*\n"
                f"- **System effect:** {step_text}\n"
                f"- **Why it matters:** {target.analogy}\n\n"
                f"*Educational note only—never open or repair powered appliances without proper supervision.*"
            )

    return generate_demo_chat_response(analysis, question)


def ask_object_question(
    analysis: ObjectAnalysis,
    selected_comp: ComponentItem | None,
    chat_history: list[dict[str, str]],
    question: str,
) -> tuple[str, bool]:
    """Answer a student question using Phase 3 live AI if available, else demo fallback.

    Returns ``(reply_markdown, used_live_ai)``.
    """
    live_fn = _find_live_ai_responder()
    if live_fn is not None:
        try:
            answer = live_fn(
                analysis=analysis,
                selected_component=selected_comp,
                chat_history=chat_history,
                question=question,
            )
            if answer and str(answer).strip():
                return str(answer), True
        except Exception as exc:  # noqa: BLE001 - graceful fallback when AI offline/fails
            demo_reply = _enhanced_demo_reply(analysis, selected_comp, question)
            return (
                f"*Live AI is currently unavailable ({exc}); showing demo fallback below.*\n\n"
                f"{demo_reply}",
                False,
            )

    return _enhanced_demo_reply(analysis, selected_comp, question), False
