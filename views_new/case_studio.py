"""
views_new/case_studio.py - The Case Studio in the NEW look (iPhone chat + evidence panel).

Same logic as Classic (core/case_flow.py, core/case.py). Stages not yet redesigned
call the Classic step screens, so nothing is missing while the redesign continues.
"""

import html

import streamlit as st

from core import case as casekit
from core.message_model import build_chat_model, message_findings
from core.schemas import CATEGORIES
from services.local_fallback import split_messages
from views import case_page, theme
from views.common import show_escalation, show_warnings
from views.iphone_chat import show_iphone_chat

E = html.escape


def _cases_by_text(case):
    """The demo case that matches this chat (gives the default viewer and group name), or None."""
    for demo in case_page.demo_cases():
        if demo["conversation"].strip() == case["conversation"].strip():
            return demo
    return None


def _list(items):
    items = [i for i in items if i]
    if not items:
        return "<p class='evn-none'>Nothing to show.</p>"
    return "<ul>" + "".join(f"<li>{E(str(i))}</li>" for i in items) + "</ul>"


def evidence_panel(result):
    """Five labelled sections. Observed evidence is separate from interpretation."""
    real = [f for f in result.categories if f.category in casekit.REAL_SIGNALS]
    interpretations = [f"{CATEGORIES.get(f.category, f.category)} (confidence: {f.confidence})" for f in real] \
        or ["No clear signs of harm in the text alone."]
    sections = [
        ("Observed evidence", result.observed_facts + [f"“{f.evidence}”" for f in real if f.evidence]),
        ("Possible interpretations", [result.summary] + interpretations),
        ("Missing context", result.missing_context),
        ("What cannot be concluded", [result.uncertainty] + list(result.assumptions_to_avoid)),
        ("Next steps", result.next_steps),
    ]
    body = "".join(f"<section><h4>{E(title)}</h4>{_list(items)}</section>" for title, items in sections)
    st.html(f"<div class='evn-paper' role='region' aria-label='Evidence panel'>{body}</div>")


def step_understand(case):
    outcome = case["analysis"]
    result = outcome.result
    demo = _cases_by_text(case)
    messages = split_messages(case["conversation"])
    st.markdown(f"<div class='evr-tag'>Case · {len(messages)} messages</div>", unsafe_allow_html=True)
    st.subheader("What might be going on?")
    st.markdown(theme.source_badge_html(outcome), unsafe_allow_html=True)
    show_escalation(outcome.escalation)
    show_warnings(outcome)
    if outcome.source != "ai":
        st.warning("📏 **Offline rules (not AI).** " + (outcome.ai_error or ""))

    base = build_chat_model(case["conversation"], main_sender=casekit.main_sender(messages),
                            preferred_viewer=(demo or {}).get("viewer"))
    names = [p["name"] for p in base["participants"]]
    viewer = case.get("viewer") if case.get("viewer") in names else base["viewer"]
    phone, side = st.columns([1, 1.15], gap="large")
    with side:
        c1, c2 = st.columns(2)
        viewer = c1.selectbox("View as", names, index=names.index(viewer) if viewer in names else 0,
                              help="Only changes whose messages are blue. The analysis does not change.")
        analysis_mode = c2.toggle("Show analysis on the chat", value=case.get("analysis_mode", True))
        case["viewer"], case["analysis_mode"] = viewer, analysis_mode
        picks = ["(none)"] + [f"{m['index'] + 1}. {m['speaker']}: {m['text'][:40]}" for m in base["messages"]]
        chosen = st.selectbox("Look closer at a message", range(len(picks)), format_func=lambda i: picks[i],
                              index=case.get("selected", -1) + 1)
        case["selected"] = chosen - 1
    selected = chosen - 1 if chosen > 0 else None
    model = build_chat_model(case["conversation"], result, viewer=viewer, preferred_viewer=(demo or {}).get("viewer"),
                             group_name=(demo or {}).get("group_name", ""), main_sender=casekit.main_sender(messages),
                             selected=selected)
    with phone:
        show_iphone_chat(model, analysis_mode=analysis_mode)
    with side:
        if selected is not None:
            found = message_findings(model, selected)
            st.info("**Message " + str(selected + 1) + ":** " + ("; ".join(found) if found else
                    "nothing flagged in this message."))
        evidence_panel(result)
    case_page.nav(0, "Trace how far it could spread")


STEP_FUNCTIONS = [step_understand, case_page.step_trace, case_page.step_evolve, case_page.step_question,
                  case_page.step_repair, case_page.step_report]


def show():
    case = st.session_state.get("case")
    if case is None:
        case_page.start_screen()
        return
    step = st.session_state.get("case_step", 0)
    st.markdown(theme.stepper([s[0] for s in case_page.STEPS], [s[1] for s in case_page.STEPS], step),
                unsafe_allow_html=True)
    with st.expander("Jump to a step"):
        st.segmented_control("Jump to a step", list(range(len(case_page.STEPS))), format_func=lambda i: case_page.STEPS[i][0],
                             default=step, key=f"case_jump_{step}", on_change=case_page.jump_to, args=(step,),
                             label_visibility="collapsed")
    STEP_FUNCTIONS[step](case)
