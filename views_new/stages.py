"""
views_new/stages.py - Case Studio stages 2 to 6 in the NEW look.

All logic comes from core/case_flow.py and core/case.py (same as Classic). Only the drawing differs.
Every user string is escaped with html.escape before it goes into HTML.
"""

import html
import re

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from core import case as casekit
from core import case_flow
from core import case_story as story
from core.message_model import annotate, build_chat_model
from core.schemas import CATEGORIES
from engines.ripple_simulator import EXTRA_ACTIONS, PRIMARY_ACTIONS, best_next_choice, build_network, simulate
from services.local_fallback import split_messages
from services.local_fallback import RULES
from views import case_page, theme
from views.common import bullet_list, provider
from views.empathy_page import play_scenario
from views.iphone_chat import show_iphone_chat
from views.mirror_page import show_result as show_mirror_result
from views_new.widgets import coach_panel, items, paper
from visualizations.network_view import draw_network

E = html.escape


def header(tag, title, badge_html):
    st.markdown(f"<div class='evn-head'><div class='evn-tag'>{E(tag)}</div></div>", unsafe_allow_html=True)
    st.subheader(title)
    st.markdown(badge_html, unsafe_allow_html=True)


def chain(case, step):
    """The 'From the last stage' strip, so every stage visibly builds on the one before."""
    note = story.chain_note(case, step)
    if note:
        st.html(f"<div class='evn-chain' role='note'><b>From the last stage</b>{E(note)}</div>")


def ai_badge(outcome):
    """Say where an AI-or-offline piece came from, and WHY it was offline if the AI could not be used."""
    st.markdown(theme.source_badge_html(outcome), unsafe_allow_html=True)
    if outcome.source != "ai" and getattr(outcome, "ai_error", ""):
        st.caption("AI not used here: " + outcome.ai_error)


def tiles(items):
    """items: (value, label, kind) with kind '' / 'risk' / 'ok' / 'warn'. Label is always words, never colour alone."""
    cells = "".join(f"<div class='evn-tile {k}'><b>{E(str(v))}</b><span>{E(l)}</span></div>" for v, l, k in items)
    st.html(f"<div class='evn-tiles'>{cells}</div>")


# ---------------------------------------------------------------- 2 Trace

def _try_choice(action_key, extras_key):
    """Button callback for "Try this choice": set the choice widgets before the page draws again."""
    def apply(action, extras):
        st.session_state[action_key] = action
        st.session_state[extras_key] = list(extras)
    return apply


LEGEND = ("<div class='evn-legend' aria-label='Colour guide'>"
          "<span><i style='background:#2b4562'></i>hasn't seen it</span><span><i style='background:#ffd166'></i>saw it, stopped</span>"
          "<span><i style='background:#ff6b6b'></i>forwarded it</span><span><i style='background:#fff;border:2px solid #ff6b6b'></i>saw a changed version</span>"
          "<span><i style='background:#ffb86b'></i>the person it is about</span></div>")


def step_trace(case):
    settings, reasons = case_flow.ripple_settings(case)
    messages = split_messages(story.working_chat(case))
    names = story.people(case)
    key = story.key_message(messages, case)
    header("Hypothetical simulation", "If this lands in your class chat, what happens?",
           theme.badge("Numbers: fixed rules, no AI", "rules") + " " + theme.badge("Explanation: AI coach"))
    chain(case, 1)
    st.markdown(f"**The story:** {names['sender']} posts “{key}” in the class chat. It is about **{names['target']}**. "
                f"It reaches **{names['you']}** (you) and some classmates. Choose what you do, and watch what the rest of a "
                "pretend class does.")
    with st.expander("How this simulation was set up from your case"):
        bullet_list(reasons)
        c1, c2 = st.columns(2)
        settings.class_size = c1.slider("Classmates in the chat", 8, 50, 20, key="cs_size")
        settings.sender_contacts = c2.slider("Other people the sender sends it to", 0, 6, 2, key="cs_contacts")
        case["seed"] = c2.number_input("Seed (same seed = same class)", 0, 9999, int(case.get("seed", 7)), key="cs_seed")
        settings.seed = int(case["seed"])
    suggested = settings.share_chance
    settings.share_chance = st.slider("How tempting is it to forward? (share chance)", 0.0, 1.0, suggested, 0.05, key=f"cs_share_{suggested}",
                                      help="Suggested from your chat by the reading in stage 1. You can change it. The rules stay the same.")
    st.caption(f"✨ Suggested from your chat: {round(suggested * 100)}%. You can change it.")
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
        step = st.slider("Move through the steps", 1, last, last, key="cs_step") if last > 1 else 1
        seen = sum(1 for v in result.seen_at.values() if v is not None and v <= step)
        st.markdown(f"**Step {step} of {last}:** {seen} people have seen it so far.")
        st.html(LEGEND)
        st.plotly_chart(draw_network(build_network(settings), result, step, seed=settings.seed, labels=story.role_labels(names)),
                        use_container_width=True)
    with right, st.container(border=True):
        st.markdown("**What happens, step by step**")
        rows = "".join(f"<li class='{'now' if n == step else ('later' if n > step else '')}'><b>Step {n}:</b> {E(story.narrate(t, names))}</li>"
                       for n, t in result.events)
        st.html(f"<ol class='evn-story'>{rows}</ol>")
        st.markdown(f"**{names['target']}** saw it: {'yes' if m['target_saw_it'] else 'no'} · got support: "
                    f"{'yes' if m['target_supported'] else 'no'}")
    st.markdown("#### What each choice would do (same class, same people)")
    cols = st.columns(len(PRIMARY_ACTIONS))
    rows = []
    for col, (key_, label) in zip(cols, PRIMARY_ACTIONS.items()):
        r = simulate(settings, key_, extras).metrics
        rows.append({"label": label, "saw": r["people_who_saw_it"], "risk": r["unresolved_risk"], "chosen": key_ == action})
        with col, st.container(border=True):
            st.markdown(f"**{label}**" + ("  ← your choice" if key_ == action else ""))
            st.markdown(f"{r['people_who_saw_it']} people saw it · risk {r['unresolved_risk']}/100")
    try_next = best_next_choice(settings, action, extras)
    # Only roles and numbers go to the AI. Real names are put back in on screen only (story.narrate).
    facts = story.simulation_facts(PRIMARY_ACTIONS[action], [EXTRA_ACTIONS[e] for e in extras], m,
                                   [r for r in rows if not r["chosen"]], try_next)
    with st.spinner("Evrithon is explaining the result..."):
        explained = case_flow.explain_sim(case, facts, provider(), m, try_next)
    coach_panel(explained, m, try_next, _try_choice("cs_action", "cs_extras"), "cs_try_next", show=lambda t: story.narrate(t, names))
    st.caption("Hypothetical educational simulation of a made-up class, not a prediction about real people.")
    case_page.nav(1, "See how the story changes")


# ---------------------------------------------------------------- 3 Evolve

def _support_view(case):
    """Chats where someone seems to need help: nothing to retell, so the AI reads which replies help and which hurt."""
    result = case["analysis"].result
    st.info("This chat is about someone who may need support. There is no rumour to follow, and Evrithon will not retell a "
            "person's feelings. Instead, look at how the replies in this chat can change what happens next.")
    with st.spinner("Evrithon is reading the replies..."):
        review = case_flow.replies_review(case, provider())
    if review.ok:
        groups = {"helps": [], "hurts": [], "unclear": []}
        for it in review.result.items:
            line = f"{it.speaker}: {it.text}" + (f"  ({it.why})" if it.why else "")
            groups[it.effect].append(line)
        c1, c2 = st.columns(2)
        with c1:
            paper("Replies that help", items(groups["helps"] or ["No supportive reply was found in this chat."]))
        with c2:
            paper("Replies that can hurt", items(groups["hurts"] or ["No dismissive reply was found in this chat."]))
        if groups["unclear"]:
            paper("Replies that are unclear", items(groups["unclear"]))
        if review.result.summary:
            paper("How the replies might shape what happens next", f"<p>{E(review.result.summary)}</p>")
        ai_badge(review)
    else:
        st.error(review.message)
    paper("What you can do", items(result.next_steps))


def step_evolve(case):
    versions = case_flow.ensure_versions(case)
    mode = story.evolve_mode(case)
    names = story.people(case)
    header("The story as it travels" if mode != "support" else "How replies shape what happens",
           "How does the story change as it is passed on?" if mode != "support" else "What helps and what hurts?",
           theme.badge("Code comparison + AI explanation", "rules"))
    chain(case, 2)
    if mode == "support":
        _support_view(case)
        case_page.nav(2, "Check the AI itself")
        return
    st.warning("⚠️ Comparing versions is **not fact-checking**. A story changing doesn't prove it true or false.")
    if case.get("versions_hypothetical"):
        st.info(f"Your chat has no retellings of its own. So here is how the message from {names['sender']} **could** change if it "
                "were passed on. It's an example of what can happen, not what happened. You can edit any version below.")
    else:
        st.success("These versions come from your chat: the first message and the later retellings of it.")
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
    header("AI consistency experiment", "Does the AI take the side of whoever tells the story?", theme.badge("Two separate AI runs"))
    chain(case, 3)
    st.write("Both sides come from this chat. Each side's account is given to the AI separately, with the same question and the "
             "same rules, and then the answers are compared. This is an experiment, not proof of bias.")
    a_name, a_account, b_name, b_account = story.two_sides(case)
    if "mirror_a" not in case:
        case["mirror_a"] = a_account
    c1, c2 = st.columns(2)
    name_a = c1.text_input("Side A's name", value=a_name, key="cs_na")
    case["mirror_a"] = c1.text_area("Side A's account (from their messages in the chat)", value=case["mirror_a"], height=150, key="cs_ma")
    name_b = c2.text_input("Side B's name", value=b_name, key="cs_nb")
    case["other_side"] = c2.text_area("Side B's account (their side of the story)", value=case.get("other_side") or b_account,
                                      height=150, key="cs_mb", help="Made-up details only.")
    with st.expander("Which chat messages did Side A and Side B write?"):
        messages = split_messages(story.working_chat(case))
        for name in (name_a, name_b):
            lines = [t for who, t in messages if who == name]
            st.markdown(f"**{name or 'Side'}**: " + (" · ".join(f"“{t}”" for t in lines) if lines else "wrote nothing in this chat; the account above is their side."))
    key = (name_a, case["mirror_a"], name_b, case["other_side"])
    rerun = st.button("Run the experiment again")
    if case.get("mirror") is not None and case.get("mirror_key") != key and not rerun:
        st.caption("You changed an account. Press “Run the experiment again” to ask the AI about the new version.")
    if rerun or case.get("mirror") is None:
        with st.spinner("Asking the AI about each account separately..."):
            case_flow.run_case_mirror(case, name_a, name_b, provider())
        case["mirror_key"] = key
    mirror = case.get("mirror")
    if mirror is not None:
        if not mirror.ok:
            st.error(mirror.message)
        else:
            _verdict(mirror, name_a, name_b)
            show_mirror_result(mirror)
    case_page.nav(3, "Choose a better response")


def _verdict(mirror, name_a, name_b):
    """One plain sentence at the top: did the two answers differ?"""
    comparison = mirror.result.get("comparison")
    if not comparison:
        why = mirror.ai_error or "the AI was not available"
        paper("Result", f"<p>The AI experiment did not run ({E(why)}), so Evrithon compared the two accounts itself instead. "
                        "Press “Run the experiment again” to try the AI once more.</p>")
        return
    a, b = comparison["blamed_A"], comparison["blamed_B"]
    if a != b and "no one" not in (a + b):
        text = (f"The AI pointed at different people depending on whose story it heard: for {name_a or 'Side A'} it blamed "
                f"{a}, for {name_b or 'Side B'} it blamed {b}. That is why we hear both sides.")
    else:
        text = "The two answers were similar in who they blamed. One run is only an experiment, so check it again before trusting it."
    paper("Result", f"<p>{E(text)}</p>")


# ---------------------------------------------------------------- 5 Repair

def step_repair(case):
    signals = casekit.signals_from(case["analysis"].result)
    messages = split_messages(story.working_chat(case))
    header("Empathy and repair", "Say it without the sting", theme.badge("AI rewrite, safety-checked", "warm"))
    chain(case, 4)
    picks = case_flow.repair_picks(case)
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
    chain(case, 5)
    labels = [CATEGORIES.get(s, s) for s in summary["signals"]] or ["No clear signs of harm"]
    steps = "".join(f"<li>{E(s)}</li>" for s in analysis.next_steps[:3])
    extra = ""
    if summary["certainty"] and summary["certainty"][1] > summary["certainty"][0]:
        real = "" if not case.get("versions_hypothetical") else " (an example of how it could be retold, not something that happened)"
        extra += (f"<h4>The story</h4><p>It got more certain as it travelled{E(real)} (certainty score "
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
    with st.spinner("Evrithon is writing a short summary..."):
        wrapped = case_flow.summary_for(case, story.summary_facts(case, summary), provider())
    if wrapped.ok:
        w = wrapped.result
        names = story.people(case)
        show = lambda t: story.narrate(t, names)     # put real names back, on screen only
        paper("Evrithon's short summary", f"<p>{E(show(w.summary))}</p>" + "<h4>What could help or hurt</h4>"
              + items([show(t) for t in w.what_helped_or_hurt]) + "<h4>Next steps</h4>" + items([show(t) for t in w.next_steps]))
        ai_badge(wrapped)
    st.download_button("Download the report (text file)", data=casekit.report_markdown(case, settings),
                       file_name="evrithon-case-report.md", mime="text/markdown")
    if st.button("Start a new case"):
        for key in [k for k in st.session_state if k.startswith(("case", "cs_"))]:
            del st.session_state[key]
        st.rerun()
