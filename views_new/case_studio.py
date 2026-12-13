"""
views_new/case_studio.py - The Case Studio in the NEW look (iPhone chat + evidence panel).

Same logic as Classic (core/case_flow.py, core/case.py). All six stages are redesigned here.
"""

import html

import streamlit as st

from core import case as casekit
from core import case_flow
from core import case_story as story
from core.message_model import build_chat_model, message_findings
from core.schemas import CATEGORIES
from services.local_fallback import split_messages
from views import case_page, theme
from views_new import home, stages
from views.common import provider, show_escalation, show_warnings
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


ESCALATION_WORDS = {"calming": "calms down", "steady": "stays about the same", "rising": "gets worse",
                    "mixed": "goes up and down", "unclear": "is hard to tell"}
SEVERITY_MARK = {"mild": "● mild", "moderate": "●● moderate", "severe": "●●● severe"}


def reading_panel(case):
    """How the AI read the WHOLE chat: its reasoning steps, who is who, how it changes over time, each message.
    Only shown when the live AI gave a deep reading that matches the real chat (see core/ai_reading.py)."""
    result = case["analysis"].result
    reading = story.ai(case)
    if case["analysis"].source != "ai" or not reading["deep"]:
        st.caption("Who is who, which message to follow and the spread settings come from Evrithon's fixed word rules "
                   "here, because no AI reading of the whole chat is available.")
        return
    parts = []
    if result.how_i_read_it:
        parts.append("<h4>How the AI reasoned</h4><ol>" + "".join(f"<li>{E(x)}</li>" for x in result.how_i_read_it) + "</ol>")
    who = [f"Started it: {reading['sender']}" if reading["sender"] else "",
           f"It is about: {reading['target']}" if reading["target"] else "",
           ("Joined in: " + ", ".join(result.people.joined_in)) if result.people.joined_in else "",
           ("Supported: " + ", ".join(result.people.supporters)) if result.people.supporters else ""]
    who = [w for w in who if w] or ["No one stands out as starting harm."]
    parts.append("<h4>Who is who</h4>" + _list(who))
    over_time = f"Over time the chat {ESCALATION_WORDS.get(result.escalation, 'is hard to tell')}."
    parts.append("<h4>How it changes over time</h4>" + _list([over_time, result.escalation_note]))
    rows = []
    for r in result.message_readings:
        bits = [r.tone, SEVERITY_MARK.get(r.severity, ""), r.role.replace("_", " ") if r.role != "neutral" else ""]
        rows.append(f"{r.number}. {r.speaker}: " + " · ".join(b for b in bits if b) + (f". {r.note}" if r.note else ""))
    parts.append("<h4>Each message, in context</h4>" + _list(rows))
    if result.spread is not None:
        parts.append(f"<h4>How it could spread</h4><p>Pull to forward: <b>{E(result.spread.forward_pull)}</b> · "
                     f"chance of exaggeration: <b>{E(result.spread.exaggeration)}</b>. {E(result.spread.reason)}</p>"
                     "<p class='evn-note'>The Trace stage turns these words into numbers with fixed rules, so the same "
                     "judgement always gives the same simulation.</p>")
    parts.append("<p class='evn-note'>AI-generated reading. The AI can be wrong; every name and message number was "
                 "checked against the real chat before use.</p>")
    st.html("<div class='evn-paper' role='region' aria-label='How the AI read this chat'>"
            "<h4 style='color:#0b7f75'>How the AI read this chat</h4>" + "".join(parts) + "</div>")


def coach_panel(coach, flags):
    """The AI coach's reading of the message the student just typed. `flags` = chips found on that message."""
    outcome = coach["outcome"]
    show_escalation(outcome.escalation)
    parts = [f"<h4>You typed</h4><p>“{E(coach['text'])}”</p>"]
    if not outcome.ok:
        parts.append(f"<p>{E(outcome.message)}</p>")
        st.html("<div class='evn-paper' role='region' aria-label='Evrithon coach'><h4 style='color:#0b7f75'>Evrithon coach</h4>" + "".join(parts) + "</div>")
        return
    result = outcome.result
    landing = [x for x in result.how_it_might_land if x.strip()]
    marks = [f"{x['symbol']} {x['label']}" for x in flags if x["kind"] != "support"]
    parts.append("<h4>How it might land</h4>" + _list(landing + ([f"Flagged: {', '.join(marks)}"] if marks else [])))
    if result.risk_level in ("concerning", "serious"):
        parts.append(f"<p><b>Risk level:</b> {E(result.risk_level)}</p>")
    kinder = result.kinder_version.strip()
    if kinder and kinder != coach["text"].strip():
        parts.append(f"<h4>A kinder way to say it</h4><p>{E(kinder)}</p>" + (f"<p>{E(result.why_it_helps)}</p>" if result.why_it_helps else ""))
    if result.uncertainty:
        parts.append(f"<h4>What cannot be known</h4><p>{E(result.uncertainty)}</p>")
    source = ("AI-generated" if outcome.source == "ai" else "Offline rules, not AI") + ". It's a suggestion, you decide."
    parts.append(f"<p class='evn-note'>{E(source)}</p>")
    st.html("<div class='evn-paper' role='region' aria-label='Evrithon coach'><h4 style='color:#0b7f75'>Evrithon coach</h4>" + "".join(parts) + "</div>")
    if outcome.source != "ai" and outcome.ai_error:
        st.caption("AI not used here: " + outcome.ai_error)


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

    base = build_chat_model(case_flow.full_conversation(case), main_sender=story.main_sender(case),
                            preferred_viewer=(demo or {}).get("viewer"))
    names = [p["name"] for p in base["participants"]]
    viewer = case.get("viewer") if case.get("viewer") in names else base["viewer"]
    phone, side = st.columns([1, 1.15], gap="large")
    with side:
        c1, c2 = st.columns(2)
        viewer = c1.selectbox("View as", names, index=names.index(viewer) if viewer in names else 0,
                              help="Only changes whose messages are blue. The analysis does not change.")
        analysis_mode = c2.toggle("Show analysis on the chat", value=case.get("analysis_mode", True))
        classmates = st.toggle("Pretend classmates reply (AI-simulated)", value=case.get("classmates", True),
                               help="They only use names already in the chat, stay kind or neutral, and are always labelled.")
        case["viewer"], case["analysis_mode"], case["classmates"] = viewer, analysis_mode, classmates
        picks = ["(none)"] + [f"{m['index'] + 1}. {m['speaker']}: {m['text'][:40]}" for m in base["messages"]]
        chosen = st.selectbox("Look closer at a message", range(len(picks)), format_func=lambda i: picks[i],
                              index=case.get("selected", -1) + 1)
        case["selected"] = chosen - 1
    selected = chosen - 1 if chosen > 0 else None
    with phone:
        phone_slot = st.container()
        typed = st.chat_input("Type a message as " + str(viewer), key="live_input", max_chars=case_flow.MAX_LIVE_CHARS)
    if typed:
        with st.spinner("Evrithon is reading your message..."):
            case_flow.send_live_message(case, typed, provider(), classmates=case.get("classmates", True))
        st.rerun()
    coach = case.get("coach")
    model = build_chat_model(case_flow.full_conversation(case), outcome.result, viewer=viewer, preferred_viewer=(demo or {}).get("viewer"),
                             group_name=(demo or {}).get("group_name", ""), main_sender=story.main_sender(case),
                             selected=selected, simulated=case_flow.simulated_indexes(case),
                             extra_findings=case_flow.live_findings(case))
    with phone_slot:
        show_iphone_chat(model, analysis_mode=analysis_mode)
        if case.get("sim_note"):
            st.caption("✦ " + case["sim_note"] + ". Pretend classmates are made up by the practice chat; they are not real people.")
        if case.get("live"):
            st.caption("Messages you type here are sent only inside this practice chat. Nothing leaves Evrithon except "
                       "the text analysed for your reply (see the privacy note).")
    with side:
        if coach:
            idx = case_flow.typed_index(case)
            coach_panel(coach, model["messages"][idx]["annotations"] if idx is not None else [])
        if selected is not None:
            found = message_findings(model, selected)
            st.info("**Message " + str(selected + 1) + ":** " + ("; ".join(found) if found else
                    "nothing flagged in this message."))
        evidence_panel(result)
        reading_panel(case)
    case_page.nav(0, "Trace how far it could spread")


STEP_FUNCTIONS = [step_understand, stages.step_trace, stages.step_evolve, stages.step_question,
                  stages.step_repair, stages.step_report]


def show():
    case = st.session_state.get("case")
    if case is None:
        home.show()
        return
    step = st.session_state.get("case_step", 0)
    st.markdown(theme.stepper([s[0] for s in case_page.STEPS], [s[1] for s in case_page.STEPS], step),
                unsafe_allow_html=True)
    with st.expander("Jump to a step"):
        st.segmented_control("Jump to a step", list(range(len(case_page.STEPS))), format_func=lambda i: case_page.STEPS[i][0],
                             default=step, key=f"case_jump_{step}", on_change=case_page.jump_to, args=(step,),
                             label_visibility="collapsed")
    STEP_FUNCTIONS[step](case)
