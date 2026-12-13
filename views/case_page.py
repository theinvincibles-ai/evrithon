"""
views/case_page.py - The Case Studio: ONE story that runs through all five tools.

Steps: 1 Understand -> 2 Trace -> 3 Evolve -> 4 Question -> 5 Repair -> Report.
All the hand-offs between steps live in core/case.py. This file only draws the screens.
"""

import json
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from core import case as casekit
from core import case_flow
from core import case_story as story
from core.schemas import CATEGORIES
from engines.ripple_simulator import EXTRA_ACTIONS, PRIMARY_ACTIONS, build_network, simulate
from services.local_fallback import split_messages
from views import theme
from views.common import bullet_list, provider, show_escalation, show_warnings
from views.empathy_page import play_scenario
from views.mirror_page import show_result as show_mirror_result
from visualizations.network_view import draw_network

DATA = Path(__file__).resolve().parent.parent / "data"
STEPS = [("Understand", "Read the chat"), ("Trace", "Watch it spread"), ("Evolve", "See the rumour change"),
         ("Question", "Check the AI"), ("Repair", "Choose kindly"), ("Report", "Your case card")]


def demo_cases():
    with open(DATA / "demo_cases.json", encoding="utf-8") as file:
        return json.load(file)


# ---------------------------------------------------------------- start screen

def load_example():
    case = next(c for c in demo_cases() if c["name"] == st.session_state["case_pick"])
    st.session_state["case_text"] = case["conversation"]
    st.session_state["case_ctx"] = case["context"]
    st.session_state["case_other"] = case["other_side"]


def read_screenshot_into_box():
    """Button callback: read the uploaded picture and put the text in the box, where the student can check and edit it."""
    from engines.screenshot_reader import read_screenshot
    picture = st.session_state.get("case_picture")
    if picture is None:
        st.session_state["picture_error"] = "Choose a picture first."
        return
    text, error = read_screenshot(picture.getvalue(), provider())
    st.session_state["picture_error"] = error
    if text:
        st.session_state["case_text"] = text
        st.session_state["picture_ok"] = True


def screenshot_reader_ui():
    st.file_uploader("Or upload a screenshot of a made-up chat", type=["png", "jpg", "jpeg", "webp"], key="case_picture",
                     help="The AI copies the messages into the box below so you can check them. Needs live AI.")
    st.button("Read the screenshot", on_click=read_screenshot_into_box)
    if st.session_state.pop("picture_ok", False):
        st.success("The AI copied the messages into the box below. Please check them and fix any mistakes before you start.")
    if st.session_state.get("picture_error"):
        st.warning(st.session_state.pop("picture_error"))


def start_screen():
    st.markdown("<div class='evr-hero'><h1>What really happened here, and what could happen next?</h1></div>",
                unsafe_allow_html=True)
    st.write("Bring one conversation. Evrithon walks you through it in five steps: **understand** it, **trace** "
             "how far it could spread, watch the rumour **evolve**, **question** the AI itself, and **repair** "
             "with a kinder response. You finish with a one-page case report.")
    st.markdown(theme.badge("AI reads and explains") + " " + theme.badge("Rules do the numbers", "rules") + " "
                + theme.badge("Nothing is saved", "warm"), unsafe_allow_html=True)
    st.write("")
    col1, col2 = st.columns([3, 1])
    col1.selectbox("Start from a made-up example", [c["name"] for c in demo_cases()], key="case_pick")
    col2.write("")
    col2.button("Load example", on_click=load_example, use_container_width=True)
    screenshot_reader_ui()
    st.text_area("Conversation (one message per line, like `Riya: hello`)", key="case_text", height=190,
                 placeholder="Neil: don't add Arjun to the group\nKabir: ok lol")
    st.text_input("Optional: what's the background?", key="case_ctx")
    st.caption("Use made-up names. Phone numbers, emails, links and IDs are hidden before anything is analysed.")
    if st.button("Start the case", type="primary"):
        with st.spinner("Reading the conversation..."):
            case, outcome = case_flow.start_case(st.session_state.get("case_text", ""), st.session_state.get("case_ctx", ""),
                                                 st.session_state.get("case_other", ""), provider())
        if case is None:
            st.error(outcome.message)
            return
        st.session_state["case"] = case
        st.session_state["case_step"] = 0
        st.rerun()


# ---------------------------------------------------------------- shared bits

def goto(step):
    st.session_state["case_step"] = step


def jump_to(step):
    """Called when the student picks a step in 'Jump to a step'."""
    picked = st.session_state.get(f"case_jump_{step}")
    if picked is not None:
        goto(picked)


def nav(step, next_label=None):
    left, right = st.columns([1, 1])
    if step > 0:
        left.button("Back", on_click=goto, args=(step - 1,), key=f"back{step}")
    if next_label:
        right.button(next_label, type="primary", on_click=goto, args=(step + 1,), key=f"next{step}",
                     use_container_width=True)


def step_header(tag, title, badge_html):
    left, right = st.columns([3, 1])
    left.markdown(f"<div class='evr-tag'>{theme.esc(tag)}</div>", unsafe_allow_html=True)
    left.subheader(title)
    right.markdown(f"<div style='text-align:right;padding-top:6px'>{badge_html}</div>", unsafe_allow_html=True)


def get_settings(case):
    """Ripple settings made from the signals (step 2), with the student's own tweaks on top."""
    return case_flow.ripple_settings(case)


# ---------------------------------------------------------------- the five steps

def step_understand(case):
    outcome = case["analysis"]
    result = outcome.result
    messages = split_messages(case["conversation"])
    flagged, rumour = casekit.flag_indices(messages)
    step_header(f"Case · {len(messages)} messages", "What might be going on?", theme.source_badge_html(outcome))
    show_escalation(outcome.escalation)
    show_warnings(outcome)
    if outcome.source != "ai":
        st.warning("📏 **Offline rules (not AI).** " + (outcome.ai_error or ""))

    left, right = st.columns([1.05, 1])
    with left, st.container(border=True):
        st.markdown(theme.chat(messages, flagged, rumour), unsafe_allow_html=True)
        st.caption("Red outline: hurtful or pressuring words. Yellow outline: possible rumour.")
    with right, st.container(border=True):
        st.markdown(f"**{result.summary}**")
        st.markdown("<div class='evr-tag' style='margin-top:10px'>Possible signs (not verdicts)</div>", unsafe_allow_html=True)
        real = [f for f in result.categories if f.category in casekit.REAL_SIGNALS]
        if not real:
            st.write("No clear signs of harm found. That doesn't mean everything is fine, only that the text alone doesn't show it.")
        for finding in real:
            dot = "#ff6b6b" if finding.category in ("social_exclusion", "harassment_or_threat", "potentially_hurtful") else "#ffd166"
            quote = f"<div class='evr-quote'>“{theme.esc(finding.evidence)}”</div>" if finding.evidence else ""
            st.markdown(f"<div class='evr-sign'><span class='evr-dot' style='background:{dot}'></span>"
                        f"<b>{theme.esc(CATEGORIES.get(finding.category, finding.category))}</b>"
                        f"{theme.meter(finding.confidence)}{quote}</div>", unsafe_allow_html=True)
        missing = "; ".join(result.missing_context[:3]) or "the wider situation"
        st.markdown(f"<div class='evr-limit'><b>What we can't know:</b> {theme.esc(result.uncertainty or 'How sure this is.')} "
                    f"Missing: {theme.esc(missing)}.</div>", unsafe_allow_html=True)
    with st.expander("What the text actually shows, and next steps"):
        a, b = st.columns(2)
        a.markdown("**Observed facts**")
        with a:
            bullet_list(result.observed_facts)
            st.markdown("**Assumptions to avoid**")
            bullet_list(result.assumptions_to_avoid)
        b.markdown("**Kind next steps**")
        with b:
            bullet_list(result.next_steps)
    nav(0, "Trace how far it could spread")


def step_trace(case):
    settings, reasons = get_settings(case)
    messages = split_messages(case["conversation"])
    target = casekit.target_name(messages)
    step_header("Hypothetical simulation", "If this lands in your class chat, what do you do?",
                theme.badge("Fixed rules, no AI", "rules"))
    st.write(f"Set up from your case. The Target in the picture stands for **{target}**. "
             "Pick an action and the same pretend classmates react differently.")
    with st.expander("How this simulation was set up from your case"):
        bullet_list(reasons)
        c1, c2 = st.columns(2)
        settings.class_size = c1.slider("Classmates in the chat", 8, 50, 20, key="cs_size")
        settings.sender_contacts = c2.slider("Other people the Sender sends it to", 0, 6, 2, key="cs_contacts")
        case["seed"] = c2.number_input("Seed (same seed = same class)", 0, 9999, int(case.get("seed", 7)), key="cs_seed")
        settings.seed = int(case["seed"])

    col1, col2 = st.columns([1, 1])
    action = col1.radio("Your main choice", list(PRIMARY_ACTIONS), format_func=PRIMARY_ACTIONS.get, key="cs_action")
    extras = col2.multiselect("You can also...", list(EXTRA_ACTIONS), format_func=EXTRA_ACTIONS.get, key="cs_extras")
    case["ripple_action"], case["ripple_extras"] = action, extras

    result = simulate(settings, action, extras)
    metrics = result.metrics
    last = max(1, metrics["spread_steps"])
    left, right = st.columns([1.15, 1])
    with left, st.container(border=True):
        step = st.slider("Watch it spread, step", 1, last, last, key="cs_step") if last > 1 else 1
        st.plotly_chart(draw_network(build_network(settings), result, step, seed=settings.seed), use_container_width=True)
        st.caption("Grey: hasn't seen it · Yellow: saw it and stopped · Coral: forwarded · White ring: saw a changed version. "
                   "Hover a dot for details.")
    with right, st.container(border=True):
        st.markdown(theme.kpis([(f"{metrics['people_who_saw_it']} / {metrics['people_in_network']}", "people saw it"),
                                (metrics["saw_changed_version"], "saw a changed version"),
                                (metrics["unresolved_risk"], "unresolved risk")]) + theme.gauge(metrics["unresolved_risk"]),
                    unsafe_allow_html=True)
        for event_step, text in result.events:
            st.markdown(f"- **Step {event_step}:** {text}")
        st.markdown(f"**{target}** saw it: {'yes' if metrics['target_saw_it'] else 'no'} · supported: "
                    f"{'yes' if metrics['target_supported'] else 'no'}")
    with st.expander("Compare your choices side by side"):
        rows = []
        for key, label in PRIMARY_ACTIONS.items():
            m = simulate(settings, key, extras).metrics
            rows.append({"Choice": label, "Saw it": m["people_who_saw_it"], "Changed version": m["saw_changed_version"],
                         "Unresolved risk": m["unresolved_risk"]})
        st.dataframe(pd.DataFrame(rows), hide_index=True, use_container_width=True)
    st.caption("Hypothetical educational simulation of a made-up class, not a prediction about real people.")
    nav(1, "See how the rumour changes")


def step_evolve(case):
    messages = split_messages(case["conversation"])
    versions = case_flow.ensure_versions(case)
    step_header("Rumour from your case", "How did the story change as it travelled?",
                theme.badge("Code comparison + AI explanation", "rules"))
    st.warning("⚠️ Comparing versions is **not fact-checking**. A story changing doesn't prove it true or false.")
    if not versions:
        st.info("No rumour or retelling was found in this chat, so there is nothing to compare yet. "
                "You can type versions of any statement below to try the tracker.")
    with st.expander("Edit or add versions", expanded=len(versions) < 3):
        count = st.number_input("How many versions?", 3, 8, max(3, len(versions)), key="cs_vcount")
        edited = []
        for i in range(int(count)):
            default = versions[i] if i < len(versions) else ""
            edited.append(st.text_area("Original (version 1)" if i == 0 else f"Version {i + 1}", value=default,
                                       key=f"cs_v{i}_{hash(default) % 9999}", height=70))
        case["versions"] = [v for v in edited if v.strip()]
    versions = case["versions"]
    if len(versions) < 3:
        st.caption("Add at least three versions (the original and two later ones) to see the changes.")
        nav(2, "Check the AI itself")
        return

    tracking = case_flow.track_rumour(case)
    if case_flow.rumour_needs_explaining(case):
        with st.spinner("Explaining the changes..."):
            case_flow.explain_rumour(case, provider())
    outcome = case["rumour_outcome"]

    columns = st.columns(min(len(versions), 4))
    for i, text in enumerate(versions):
        with columns[i % len(columns)]:
            if i == 0:
                body, chips = theme.esc(text), "<span class='evr-chip t'>original</span>"
            else:
                step = tracking["steps"][i - 1]
                body = step["highlight_html"]
                chips = "".join(f"<span class='evr-chip'>{theme.esc(name.lower())}</span>" for name, _ in step["changes"]) \
                        or "<span class='evr-chip t'>small wording changes</span>"
            st.markdown(f"<div class='evr-ver'><h4>{'Version 1 · original' if i == 0 else f'Version {i + 1}'}</h4>"
                        f"<p>{body}</p>{chips}</div>", unsafe_allow_html=True)
    st.write("")
    left, right = st.columns([1, 1])
    with left, st.container(border=True):
        figure = go.Figure(go.Scatter(x=[f"V{i + 1}" for i in range(len(versions))], y=tracking["certainty_path"],
                                      mode="lines+markers", line=dict(color="#ffd166", width=3), marker=dict(size=9)))
        figure.update_layout(height=230, margin=dict(l=10, r=10, t=36, b=10), title="How sure does it sound?",
                             paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font=dict(color="#e6f0f7"),
                             yaxis=dict(gridcolor="#24415f", title="certainty − doubt words"))
        st.plotly_chart(figure, use_container_width=True)
    with right, st.container(border=True):
        st.markdown(theme.source_badge_html(outcome), unsafe_allow_html=True)
        if outcome.ok:
            st.write(outcome.result.overall_change)
            st.markdown("**Questions to ask before sharing**")
            bullet_list(outcome.result.questions_to_ask)
    nav(2, "Check the AI itself")


def step_question(case):
    messages = split_messages(case["conversation"])
    step_header("AI consistency experiment", "Does the AI take the side of whoever tells the story?",
                theme.badge("Two separate AI runs"))
    st.write("We turn the two sides of your case into two accounts, then ask the same question about each, "
             "in separate runs with the same rules and settings. This is an experiment, not proof of bias.")
    sender = story.main_sender(case, messages)
    case_flow.ensure_mirror_account(case)
    c1, c2 = st.columns(2)
    name_a = c1.text_input("Side A's name", value=sender or "", key="cs_na")
    case["mirror_a"] = c1.text_area("Side A's account (from the chat)", value=case["mirror_a"], height=150, key="cs_ma")
    name_b = c2.text_input("Side B's name", value=casekit.target_name(messages) if casekit.target_name(messages) != "the Target" else "", key="cs_nb")
    case["other_side"] = c2.text_area("Side B's account (their side of the story)", value=case.get("other_side", ""),
                                      height=150, key="cs_mb",
                                      help="Write how the other person might tell it. Use made-up details.")
    if st.button("Run the experiment", type="primary"):
        with st.spinner("Asking the AI about each account separately..."):
            case_flow.run_case_mirror(case, name_a, name_b, provider())
    mirror = case.get("mirror")
    if mirror is not None:
        if not mirror.ok:
            st.error(mirror.message)
        else:
            show_mirror_result(mirror)
    nav(3, "Choose a better response")


def step_repair(case):
    analysis = case["analysis"].result
    messages = split_messages(case["conversation"])
    signals = casekit.signals_from(analysis)
    step_header("Empathy and repair", "Say it without the sting", theme.badge("AI rewrite, safety-checked", "warm"))
    picks = case_flow.repair_picks(case)
    if case_flow.rewrites_needed(case):
        with st.spinner("Writing kinder versions..."):
            case_flow.make_rewrites(case, provider())
    if not picks:
        st.info("No hurtful messages were found to rewrite. Practise with the story below instead.")
    for (speaker, text), outcome in zip(case.get("rewrite_sources", []), case["rewrites"]):
        if not outcome.ok:
            st.error(outcome.message)
            continue
        a, b = st.columns(2)
        a.markdown(f"<div class='evr-before'><div class='evr-tag'>Before · {theme.esc(speaker)}</div>"
                   f"<p>{theme.esc(text)}</p></div>", unsafe_allow_html=True)
        b.markdown(f"<div class='evr-after'><div class='evr-tag'>After</div><p>{theme.esc(outcome.result.rewrite)}</p></div>",
                   unsafe_allow_html=True)
        st.caption(f"Kept: {outcome.result.intent_kept}  ·  Changed: " + "; ".join(outcome.result.what_changed)
                   + "  ·  " + ("AI-generated" if outcome.source == "ai" else "offline rules, not AI"))
    st.write("")
    scenario = casekit.scenario_for(signals, story.ai(case)["severity"])
    st.markdown("<div class='evr-tag'>Practise the real choice · written in advance, not AI-generated</div>", unsafe_allow_html=True)
    case["choice"] = play_scenario(scenario, key_prefix="case_")
    st.info("It's never the targeted person's job to fix this alone. A trusted adult can help.")
    nav(4, "See my case report")


def step_report(case):
    settings, _ = get_settings(case)
    summary = casekit.report_summary(case, settings)
    analysis = case["analysis"].result
    step_header("Case report", "What we found, and what to do", theme.source_badge_html(case["analysis"]))
    a, b, c = st.columns(3)
    labels = [CATEGORIES.get(s, s) for s in summary["signals"]] or ["No clear signs of harm"]
    a.markdown("<div class='evr-report'><div class='evr-tag'>What we saw</div><p style='margin-top:8px'><b>"
               + theme.esc(", ".join(labels)) + "</b></p><p class='evr-ph'>" + theme.esc(analysis.summary) + "</p></div>",
               unsafe_allow_html=True)
    b.markdown(f"<div class='evr-report'><div class='evr-tag'>How far it could spread</div><p class='evr-big' "
               f"style='margin-top:8px'>{summary['risk_before']} <span class='evr-ph'>→</span> "
               f"<span style='color:#2ec4b6'>{summary['risk_after']}</span></p><p class='evr-ph'>Unresolved risk (0-100) if "
               f"forwarded vs. verify, report, tell an adult and support. {summary['saw_before']} → {summary['saw_after']} "
               f"of {summary['people']} people saw it. Hypothetical simulation.</p></div>", unsafe_allow_html=True)
    steps = "".join(f"<li>{theme.esc(s)}</li>" for s in analysis.next_steps[:3])
    c.markdown(f"<div class='evr-report'><div class='evr-tag'>A better response</div><ul style='margin-top:8px'>{steps}</ul>"
               "<p class='evr-ph'>The targeted person never has to fix this alone.</p></div>", unsafe_allow_html=True)
    st.write("")
    if summary["certainty"] and summary["certainty"][1] > summary["certainty"][0]:
        st.markdown(f"🧬 **The rumour got more certain** as it travelled (certainty score {summary['certainty'][0]} → "
                    f"{summary['certainty'][1]}).")
    mirror = case.get("mirror")
    if mirror is not None and mirror.ok and mirror.result["comparison"]:
        st.markdown("🪞 **AI check:** the two runs are on the Question step. Read them with care, one run is only an experiment.")
    st.download_button("Download the report (text file)", data=casekit.report_markdown(case, settings),
                       file_name="evrithon-case-report.md", mime="text/markdown")
    st.caption("Evrithon is a learning tool, not a crisis service. If someone is in danger, tell a trusted adult or call 112 (India).")
    left, _ = st.columns([1, 2])
    if left.button("Start a new case"):
        for key in [k for k in st.session_state if k.startswith(("case", "cs_"))]:
            del st.session_state[key]
        st.rerun()


# ---------------------------------------------------------------- page

def show():
    case = st.session_state.get("case")
    if case is None:
        start_screen()
        return
    step = st.session_state.get("case_step", 0)
    st.markdown(theme.stepper([s[0] for s in STEPS], [s[1] for s in STEPS], step), unsafe_allow_html=True)
    with st.expander("Jump to a step"):
        st.segmented_control("Jump to a step", list(range(len(STEPS))), format_func=lambda i: STEPS[i][0], default=step,
                             key=f"case_jump_{step}", on_change=jump_to, args=(step,), label_visibility="collapsed")
    [step_understand, step_trace, step_evolve, step_question, step_repair, step_report][step](case)
