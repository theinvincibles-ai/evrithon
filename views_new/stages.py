"""
views_new/stages.py - Case Studio stages 2 to 6 in the NEW look.

All logic comes from core/case_flow.py and core/case.py (same as Classic). Only the drawing differs.
Every user string is escaped with html.escape before it goes into HTML.
"""

import html

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from core import case as casekit
from core import case_flow
from core.message_model import build_chat_model
from core.schemas import CATEGORIES
from engines.ripple_simulator import EXTRA_ACTIONS, PRIMARY_ACTIONS, build_network, simulate
from services.local_fallback import split_messages
from views import case_page, theme
from views.common import bullet_list, provider
from views.empathy_page import play_scenario
from views.iphone_chat import show_iphone_chat
from views.mirror_page import show_result as show_mirror_result
from visualizations.network_view import draw_network

E = html.escape


def header(tag, title, badge_html):
    st.markdown(f"<div class='evn-head'><div class='evn-tag'>{E(tag)}</div></div>", unsafe_allow_html=True)
    st.subheader(title)
    st.markdown(badge_html, unsafe_allow_html=True)


def tiles(items):
    """items: (value, label, kind) with kind '' / 'risk' / 'ok' / 'warn'. Label is always words, never colour alone."""
    cells = "".join(f"<div class='evn-tile {k}'><b>{E(str(v))}</b><span>{E(l)}</span></div>" for v, l, k in items)
    st.html(f"<div class='evn-tiles'>{cells}</div>")


# ---------------------------------------------------------------- 2 Trace

def step_trace(case):
    settings, reasons = case_flow.ripple_settings(case)
    messages = split_messages(case["conversation"])
    target = casekit.target_name(messages)
    header("Hypothetical simulation", "If this lands in your class chat, what do you do?", theme.badge("Fixed rules, no AI", "rules"))
    st.write(f"Set up from your case. The Target in the picture stands for **{target}**. Pick an action and the same pretend classmates react differently.")
    with st.expander("How this simulation was set up from your case"):
        bullet_list(reasons)
        c1, c2 = st.columns(2)
        settings.class_size = c1.slider("Classmates in the chat", 8, 50, 20, key="cs_size")
        settings.sender_contacts = c2.slider("Other people the Sender sends it to", 0, 6, 2, key="cs_contacts")
        case["seed"] = c2.number_input("Seed (same seed = same class)", 0, 9999, int(case.get("seed", 7)), key="cs_seed")
        settings.seed = int(case["seed"])
    col1, col2 = st.columns(2)
    action = col1.radio("Your main choice", list(PRIMARY_ACTIONS), format_func=PRIMARY_ACTIONS.get, key="cs_action")
    extras = col2.multiselect("You can also...", list(EXTRA_ACTIONS), format_func=EXTRA_ACTIONS.get, key="cs_extras")
    case["ripple_action"], case["ripple_extras"] = action, extras

    result = simulate(settings, action, extras)
    m = result.metrics
    risk = m["unresolved_risk"]
    tiles([(f"{m['people_who_saw_it']} / {m['people_in_network']}", "people saw it", ""),
           (m["saw_changed_version"], "saw a changed version", "warn" if m["saw_changed_version"] else "ok"),
           (risk, "unresolved risk (0-100)", "risk" if risk >= 60 else ("warn" if risk >= 30 else "ok"))])
    last = max(1, m["spread_steps"])
    left, right = st.columns([1.15, 1])
    with left, st.container(border=True):
        step = st.slider("Watch it spread, step", 1, last, last, key="cs_step") if last > 1 else 1
        st.plotly_chart(draw_network(build_network(settings), result, step, seed=settings.seed), use_container_width=True)
        st.caption("Grey: hasn't seen it · Yellow: saw it and stopped · Coral: forwarded · White ring: saw a changed version.")
    with right, st.container(border=True):
        st.markdown("**What happened, step by step**")
        for event_step, text in result.events:
            st.markdown(f"- **Step {event_step}:** {text}")
        st.markdown(f"**{target}** saw it: {'yes' if m['target_saw_it'] else 'no'} · supported: {'yes' if m['target_supported'] else 'no'}")
    with st.expander("Compare your choices side by side"):
        rows = []
        for key, label in PRIMARY_ACTIONS.items():
            r = simulate(settings, key, extras).metrics
            rows.append({"Choice": label, "Saw it": r["people_who_saw_it"], "Changed version": r["saw_changed_version"],
                         "Unresolved risk": r["unresolved_risk"]})
        st.dataframe(pd.DataFrame(rows), hide_index=True, use_container_width=True)
    st.caption("Hypothetical educational simulation of a made-up class, not a prediction about real people.")
    case_page.nav(1, "See how the rumour changes")


# ---------------------------------------------------------------- 3 Evolve

def step_evolve(case):
    versions = case_flow.ensure_versions(case)
    header("Rumour from your case", "How did the story change as it travelled?",
           theme.badge("Code comparison + AI explanation", "rules"))
    st.warning("⚠️ Comparing versions is **not fact-checking**. A story changing doesn't prove it true or false.")
    if not versions:
        st.info("No rumour or retelling was found in this chat. You can type versions of any statement below to try the tracker.")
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
        case_page.nav(2, "Check the AI itself")
        return
    tracking = case_flow.track_rumour(case)
    if case_flow.rumour_needs_explaining(case):
        with st.spinner("Explaining the changes..."):
            case_flow.explain_rumour(case, provider())
    outcome = case["rumour_outcome"]

    cols = st.columns(min(len(versions), 4))
    for i, text in enumerate(versions):
        with cols[i % len(cols)]:
            if i == 0:
                body, chips, title = E(text), "<span class='evn-chip t'>original</span>", "Version 1 · original"
            else:
                step = tracking["steps"][i - 1]
                body = step["highlight_html"]       # built by the tracker, already escaped
                chips = "".join(f"<span class='evn-chip'>{E(name.lower())}</span>" for name, _ in step["changes"]) \
                    or "<span class='evn-chip t'>small wording changes</span>"
                title = f"Version {i + 1}"
            st.html(f"<div class='evn-ver'><h5>{E(title)}</h5><p>{body}</p>{chips}</div>")
    st.write("")
    left, right = st.columns(2)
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
    case_page.nav(2, "Check the AI itself")


# ---------------------------------------------------------------- 4 Question

def step_question(case):
    messages = split_messages(case["conversation"])
    header("AI consistency experiment", "Does the AI take the side of whoever tells the story?", theme.badge("Two separate AI runs"))
    st.write("We turn the two sides of your case into two accounts, then ask the same question about each, in separate runs with "
             "the same rules and settings. This is an experiment, not proof of bias.")
    sender = casekit.main_sender(messages)
    case_flow.ensure_mirror_account(case)
    c1, c2 = st.columns(2)
    name_a = c1.text_input("Side A's name", value=sender or "", key="cs_na")
    case["mirror_a"] = c1.text_area("Side A's account (from the chat)", value=case["mirror_a"], height=150, key="cs_ma")
    target = casekit.target_name(messages)
    name_b = c2.text_input("Side B's name", value=target if target != "the Target" else "", key="cs_nb")
    case["other_side"] = c2.text_area("Side B's account (their side of the story)", value=case.get("other_side", ""),
                                      height=150, key="cs_mb", help="Write how the other person might tell it. Use made-up details.")
    if st.button("Run the experiment", type="primary"):
        with st.spinner("Asking the AI about each account separately..."):
            case_flow.run_case_mirror(case, name_a, name_b, provider())
    mirror = case.get("mirror")
    if mirror is not None:
        if not mirror.ok:
            st.error(mirror.message)
        else:
            show_mirror_result(mirror)
    case_page.nav(3, "Choose a better response")


# ---------------------------------------------------------------- 5 Repair

def step_repair(case):
    signals = casekit.signals_from(case["analysis"].result)
    messages = split_messages(case["conversation"])
    header("Empathy and repair", "Say it without the sting", theme.badge("AI rewrite, safety-checked", "warm"))
    picks = casekit.messages_to_repair(messages)
    if case_flow.rewrites_needed(case):
        with st.spinner("Writing kinder versions..."):
            case_flow.make_rewrites(case, provider())
    if not picks:
        st.info("No hurtful messages were found to rewrite. Practise with the story below instead.")
    pairs = [(sp, tx, o) for (sp, tx), o in zip(case.get("rewrite_sources", []), case["rewrites"])]
    good = [(sp, tx, o) for sp, tx, o in pairs if o.ok]
    for sp, tx, o in pairs:
        if not o.ok:
            st.error(o.message)
    if good:
        before = "\n".join(f"{sp}: {tx}" for sp, tx, _ in good)
        after = "\n".join(f"{sp}: {o.result.rewrite}" for sp, _, o in good)
        viewer = case.get("viewer")
        left, right = st.columns(2, gap="large")
        with left:
            st.markdown("**Before · what was sent**")
            show_iphone_chat(build_chat_model(before, viewer=viewer, group_name="Original"), show_caption=False)
        with right:
            st.markdown("**After · suggested, not sent**")
            show_iphone_chat(build_chat_model(after, viewer=viewer, group_name="Suggested, not sent"), show_caption=False)
        for sp, _, o in good:
            st.caption(f"{sp}: kept: {o.result.intent_kept} · changed: " + "; ".join(o.result.what_changed)
                       + " · " + ("AI-generated" if o.source == "ai" else "offline rules, not AI"))
        st.caption("The right-hand phone shows suggestions only. Nothing is sent anywhere. Times on the phones are illustrative.")
    st.write("")
    st.markdown("<div class='evn-tag'>Practise the real choice · written in advance, not AI-generated</div>", unsafe_allow_html=True)
    case["choice"] = play_scenario(casekit.scenario_for(signals), key_prefix="case_")
    st.info("It's never the targeted person's job to fix this alone. A trusted adult can help.")
    case_page.nav(4, "See my case report")


# ---------------------------------------------------------------- 6 Report

def step_report(case):
    settings, _ = case_flow.ripple_settings(case)
    summary = casekit.report_summary(case, settings)
    analysis = case["analysis"].result
    header("Case report", "What we found, and what to do", theme.source_badge_html(case["analysis"]))
    labels = [CATEGORIES.get(s, s) for s in summary["signals"]] or ["No clear signs of harm"]
    steps = "".join(f"<li>{E(s)}</li>" for s in analysis.next_steps[:3])
    extra = ""
    if summary["certainty"] and summary["certainty"][1] > summary["certainty"][0]:
        extra += (f"<h4>The rumour</h4><p>It got more certain as it travelled (certainty score "
                  f"{E(str(summary['certainty'][0]))} → {E(str(summary['certainty'][1]))}).</p>")
    mirror = case.get("mirror")
    if mirror is not None and mirror.ok and mirror.result["comparison"]:
        extra += "<h4>AI check</h4><p>Two separate AI runs are on the Question step. One run is only an experiment.</p>"
    st.html(f"""<div class='evn-sheet' role='region' aria-label='Case report'>
<h3>Case report</h3>
<h4>What we saw</h4><p><b>{E(', '.join(labels))}</b></p><p>{E(analysis.summary)}</p>
<h4>How far it could spread (hypothetical simulation)</h4>
<p class='big'>{E(str(summary['risk_before']))} → <span class='good'>{E(str(summary['risk_after']))}</span></p>
<p>Unresolved risk (0-100) if forwarded, then if people verify, report, tell an adult and support.
{E(str(summary['saw_before']))} → {E(str(summary['saw_after']))} of {E(str(summary['people']))} people saw it.</p>
<h4>A better response</h4><ul>{steps}</ul><p>The targeted person never has to fix this alone.</p>{extra}
<p class='evn-note'>Evrithon is a learning tool, not a crisis service. If someone is in danger, tell a trusted adult or call 112 (India).</p>
</div>""")
    st.write("")
    st.download_button("Download the report (text file)", data=casekit.report_markdown(case, settings),
                       file_name="evrithon-case-report.md", mime="text/markdown")
    if st.button("Start a new case"):
        for key in [k for k in st.session_state if k.startswith(("case", "cs_"))]:
            del st.session_state[key]
        st.rerun()
