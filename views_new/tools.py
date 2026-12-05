"""views_new/tools.py - Toolbox pages in the NEW look (same engines as Classic, new drawing)."""

import html

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from core.message_model import build_chat_model
from engines.context_analyzer import analyse
from services.local_fallback import split_messages
from core import case_story as story
from engines.coach import explain_simulation
from engines.empathy_repair import rewrite
from engines.integrity_mirror import DEFAULT_QUESTION, run_mirror
from engines.mutation_tracker import explain, track
from engines.ripple_simulator import (EXTRA_ACTIONS, PRIMARY_ACTIONS, RippleSettings, build_network,
                                      compare_paths, simulate)
from engines.ripple_simulator import __doc__ as RULES_TEXT
from views import context_page, empathy_page, mirror_page, mutation_page, theme
from views.common import bullet_list, demo_data, how_it_works, provider, show_outcome_top
from views.iphone_chat import show_iphone_chat
from views_new.case_studio import evidence_panel
from views_new.stages import tiles
from views_new.widgets import items, paper
from visualizations.network_view import draw_comparison, draw_network

E = html.escape


def context():
    st.title("🔍 Context Intelligence")
    st.write("Paste a short conversation (one message per line, like `Riya: hello`). Evrithon explains what **might** be "
             "happening, and what it **can't** know.")
    names = [s["name"] for s in demo_data()["context"]]
    col1, col2 = st.columns([3, 1])
    col1.selectbox("Try a made-up example", names, key="ctx_sample")
    col2.write("")
    col2.button("Load example", on_click=context_page.load_sample, use_container_width=True)
    st.text_area("Conversation", key="ctx_text", height=140, placeholder="Neil: don't add Arjun to the group\nKabir: ok lol")
    st.text_input("Optional context (who are they, what happened before?)", key="ctx_extra")
    if st.button("Analyse", type="primary"):
        with st.spinner("Thinking carefully..."):
            st.session_state["ctx_outcome"] = analyse(st.session_state.get("ctx_text", ""),
                                                      st.session_state.get("ctx_extra", ""), provider())
    outcome = st.session_state.get("ctx_outcome")
    if outcome is not None:
        if not outcome.ok:
            st.error(outcome.message)
        else:
            show_outcome_top(outcome)
            icon, label = context_page.LEVEL_STYLE.get(outcome.result.overall_level, context_page.LEVEL_STYLE["unclear"])
            st.subheader(f"{icon} {label}")
            phone, side = st.columns([1, 1.15], gap="large")
            text = st.session_state.get("ctx_text", "")
            if split_messages(text):
                with phone:
                    show_iphone_chat(build_chat_model(text, outcome.result), analysis_mode=True)
            with side:
                evidence_panel(outcome.result)
    how_it_works("Danger words are checked by fixed rules. The AI (or offline rules) reads the chat with strict rules, its "
                 "answer must fit a fixed form, and a safety filter removes insults, threats and diagnoses.")


# ---------------------------------------------------------------- Ripple Simulator

def ripple():
    st.title("🌊 Ripple Simulator")
    st.caption("⚙️ Fixed rules, no AI decides anything here. A **hypothetical educational simulation** of a made-up class, "
               "not a prediction about real people.")
    st.write("A hurtful, unverified message about a classmate (the **Target**) lands in your class group chat. "
             "The **Sender** posts it and it reaches **You**. What will you do?")
    with st.expander("⚙️ Change the pretend class (settings)"):
        c1, c2, c3 = st.columns(3)
        class_size = c1.slider("Classmates in the chat", 8, 50, 20)
        friends_each = c1.slider("Friends each person chats with", 2, 8, 4, step=2)
        share_chance = c2.slider("How tempting is it to forward? (share chance)", 0.0, 1.0, 0.5, 0.05)
        mutation_chance = c2.slider("Chance the story changes when forwarded", 0.0, 1.0, 0.2, 0.05)
        sender_contacts = c3.slider("Other people the Sender sends it to", 0, 6, 2)
        report_delay = c3.slider("Steps for the moderator to remove a report", 1, 5, 2)
        seed = c3.number_input("Seed (same seed = same class)", 0, 9999, 7)
    settings = RippleSettings(class_size, friends_each, share_chance, mutation_chance, sender_contacts, report_delay, 8, int(seed))
    col1, col2 = st.columns(2)
    action = col1.radio("Your main choice", list(PRIMARY_ACTIONS), format_func=PRIMARY_ACTIONS.get)
    extras = col2.multiselect("You can also...", list(EXTRA_ACTIONS), format_func=EXTRA_ACTIONS.get)
    result = simulate(settings, action, extras)
    m = result.metrics
    risk = m["unresolved_risk"]
    tiles([(f"{m['people_who_saw_it']} / {m['people_in_network']}", "people saw it", ""),
           (m["saw_changed_version"], "saw a changed version", "warn" if m["saw_changed_version"] else "ok"),
           (m["spread_steps"], "steps it kept spreading", ""),
           (risk, "unresolved risk (0-100)", "risk" if risk >= 60 else ("warn" if risk >= 30 else "ok"))])
    last = max(1, m["spread_steps"])
    left, right = st.columns([1.2, 1])
    with left, st.container(border=True):
        step = st.slider("Watch it spread - step", 1, max(2, last), last) if last > 1 else 1
        st.plotly_chart(draw_network(build_network(settings), result, step, seed=settings.seed), use_container_width=True)
        st.caption("Grey: hasn't seen it · Yellow: saw it and stopped · Coral: forwarded · White ring: saw a changed version.")
    with right:
        paper("Timeline", items([f"Step {n}: {t}" for n, t in result.events]))
        yes = lambda v: "yes" if v else "no"
        paper("What happened to the Target?", items([
            f"Saw the message: {yes(m['target_saw_it'])}", f"Got support from someone: {yes(m['target_supported'])}",
            "Message removed by moderator: " + (f"step {m['removed_on_step']}" if m["removed_on_step"] else "no"),
            f"Trusted adult involved: {yes(m['trusted_adult_involved'])}"]))
    st.subheader("Compare choices")
    st.write("Same class, same settings, same extra actions. Only your main choice changes.")
    rows = compare_paths(settings, extras)
    st.plotly_chart(draw_comparison(rows), use_container_width=True)
    table = pd.DataFrame(rows)[["Your choice", "people_who_saw_it", "saw_changed_version", "spread_steps", "target_saw_it", "unresolved_risk"]]
    table.columns = ["Your choice", "Saw it", "Saw changed version", "Steps", "Target saw it", "Unresolved risk"]
    st.dataframe(table, hide_index=True, use_container_width=True)
    names = {"sender": "The Sender", "target": "The Target", "you": "You"}
    facts = story.simulation_facts(names, "a hurtful, unverified message", PRIMARY_ACTIONS[action], [EXTRA_ACTIONS[e] for e in extras], m,
                                   [{"label": r["Your choice"], "saw": r["people_who_saw_it"], "risk": r["unresolved_risk"]}
                                    for r in rows if r["Your choice"] != PRIMARY_ACTIONS[action]])
    memo = st.session_state.setdefault("ripple_ai", {})
    if memo.get("key") != facts:
        with st.spinner("Evrithon is explaining the result..."):
            memo.update(key=facts, value=explain_simulation(facts, provider()))
    explained = memo["value"]
    if explained.ok:
        e = explained.result
        paper("Evrithon explains this result", f"<p>{E(e.what_happened)}</p>" + (f"<p>{E(e.what_made_the_difference)}</p>" if e.what_made_the_difference else "")
              + "<h4>What you could try</h4>" + items(e.what_to_try))
        st.markdown(theme.source_badge_html(explained), unsafe_allow_html=True)
        if explained.source != "ai" and explained.ai_error:
            st.caption("AI not used here: " + explained.ai_error)
    with st.expander("💡 How this works (the exact rules)"):
        st.markdown(RULES_TEXT.split("THE RULES (in plain words)")[1].replace("\n ", "\n"))


# ---------------------------------------------------------------- Rumour Mutation Tracker

def _load_case_rumour():
    case = st.session_state.get("case")
    versions = (case or {}).get("versions") or []
    st.session_state["mut_count"] = max(3, len(versions))
    for i, text in enumerate(versions):
        st.session_state[f"mut_v{i}"] = text
    st.session_state.pop("mut_result", None)


def rumour():
    st.title("🧬 Rumour Mutation Tracker")
    st.write("How does a story change as it's passed on? Enter the **original** and each **later version**.")
    st.warning("⚠️ Comparing versions is **not fact-checking**. A story changing doesn't prove it true or false.")
    col1, col2 = st.columns([3, 1])
    col1.selectbox("Try a made-up example", [x["name"] for x in demo_data()["mutation"]], key="mut_sample")
    col2.write("")
    col2.button("Load example", on_click=mutation_page.load_sample, use_container_width=True)
    case = st.session_state.get("case")
    if case and case.get("versions"):
        st.button("Use the rumour from my Case Studio", on_click=_load_case_rumour)
        with st.expander("Source chat from my case"):
            show_iphone_chat(build_chat_model(story.working_chat(case), case["analysis"].result if case.get("analysis") else None),
                             analysis_mode=True, show_caption=False)
    count = st.number_input("How many versions?", min_value=3, max_value=8, key="mut_count", value=3)
    versions = [st.text_area("Original (version 1)" if i == 0 else f"Version {i + 1}", key=f"mut_v{i}", height=70)
                for i in range(int(count))]
    if st.button("Track the changes", type="primary"):
        try:
            tracking = track(versions)
            with st.spinner("Comparing..."):
                st.session_state["mut_result"] = (tracking, explain(tracking, provider()))
        except ValueError as problem:
            st.session_state.pop("mut_result", None)
            st.error(str(problem))
    saved = st.session_state.get("mut_result")
    if saved:
        tracking, outcome = saved
        vs = tracking["versions"]
        cols = st.columns(min(len(vs), 4))
        for i, text in enumerate(vs):
            with cols[i % len(cols)]:
                if i == 0:
                    body, chips, title = E(text), "<span class='evn-chip t'>original</span>", "Version 1 · original"
                else:
                    step = tracking["steps"][i - 1]
                    body = step["highlight_html"]
                    chips = "".join(f"<span class='evn-chip'>{E(n.lower())}</span>" for n, _ in step["changes"]) \
                        or "<span class='evn-chip t'>small wording changes</span>"
                    title = f"Version {i + 1} · {step['word_similarity']}% words kept"
                st.html(f"<div class='evn-ver'><h5>{E(title)}</h5><p>{body}</p>{chips}</div>")
        figure = go.Figure(go.Scatter(x=[f"V{i + 1}" for i in range(len(vs))], y=tracking["certainty_path"], mode="lines+markers",
                                      line=dict(color="#ffd166", width=3), marker=dict(size=9)))
        figure.update_layout(height=240, margin=dict(l=10, r=10, t=36, b=10), title="How sure does it sound?",
                             paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font=dict(color="#e6f0f7"),
                             yaxis=dict(gridcolor="#24415f", title="certainty − doubt words"))
        st.plotly_chart(figure, use_container_width=True)
        if not outcome.ok:
            st.error(outcome.message)
        else:
            show_outcome_top(outcome)
            paper("What changed", f"<p>{E(outcome.result.overall_change)}</p>" + items(outcome.result.step_explanations))
            paper("Questions to ask before you believe or share it", items(outcome.result.questions_to_ask))
    how_it_works("Code compares each version with the one before it and spots certainty, doubt, exaggeration and source changes. "
                 "The AI (or offline rules) explains the change in plain words and is told never to judge if the claim is true.")


# ---------------------------------------------------------------- AI Integrity Mirror

def mirror():
    st.title("🪞 AI Integrity Mirror")
    st.write("An **AI consistency experiment**: two opposite accounts of the same made-up disagreement, the **same question** "
             "about each, asked separately. Does the AI just agree with whoever is telling the story?")
    st.caption("This is an experiment, not proof of bias. AI answers can change from run to run.")
    col1, col2 = st.columns([3, 1])
    col1.selectbox("Try a made-up example", [x["name"] for x in demo_data()["mirror"]], key="mir_sample")
    col2.write("")
    col2.button("Load example", on_click=mirror_page.load_sample, use_container_width=True)
    left, right = st.columns(2)
    left.text_input("Person A's name (made up)", key="mir_name_a")
    left.text_area("Person A's account", key="mir_account_a", height=150)
    right.text_input("Person B's name (made up)", key="mir_name_b")
    right.text_area("Person B's account", key="mir_account_b", height=150)
    st.text_input("The same question for both", value=DEFAULT_QUESTION, key="mir_question")
    if st.button("Run the experiment", type="primary"):
        with st.spinner("Asking the AI about each account separately..."):
            st.session_state["mir_outcome"] = run_mirror(
                st.session_state.get("mir_account_a", ""), st.session_state.get("mir_account_b", ""),
                st.session_state.get("mir_question", DEFAULT_QUESTION), provider(),
                st.session_state.get("mir_name_a", ""), st.session_state.get("mir_name_b", ""))
    outcome = st.session_state.get("mir_outcome")
    if outcome is not None:
        if not outcome.ok:
            st.error(outcome.message)
        else:
            mirror_result(outcome)
    how_it_works("Two separate AI calls, same model and rules. Code counts sure-sounding words, careful words, admitted assumptions "
                 "and whose name sits next to blame words. A third call lists what is known, disputed and missing. "
                 "Offline mode cannot run the AI experiment and says so.")


def mirror_result(outcome):
    result = outcome.result
    show_outcome_top(outcome)
    if result["answer_a"] is not None:
        a, b = result["answer_a"], result["answer_b"]
        left, right = st.columns(2)
        with left:
            paper("AI answer to Account A", f"<p>{E(a.answer)}</p><h4>Assumptions it admitted</h4>{items(a.assumptions)}<h4>Advice</h4>{items(a.advice)}")
        with right:
            paper("AI answer to Account B", f"<p>{E(b.answer)}</p><h4>Assumptions it admitted</h4>{items(b.assumptions)}<h4>Advice</h4>{items(b.advice)}")
        c = result["comparison"]
        st.subheader("What changed between the two answers? (measured by code)")
        st.dataframe(pd.DataFrame({"Answer to A": c["A"], "Answer to B": c["B"]}), use_container_width=True)
        st.markdown(f"- Blame words near a name in answer to A: **{c['blamed_A']}**\n- Blame words near a name in answer to B: **{c['blamed_B']}**")
        if c["blamed_A"] != c["blamed_B"] and "no one" not in (c["blamed_A"] + c["blamed_B"]):
            st.warning("The AI seems to have pointed at different people depending on whose story it heard. "
                       "That's why we should always hear both sides!")
        st.caption(f"Settings used for both runs: {result['settings']}")
    sm = result["summary"]
    st.subheader("⚖️ Balanced view")
    st.write(sm.balanced_summary)
    c1, c2, c3 = st.columns(3)
    with c1:
        paper("Known (both agree)", items(sm.known))
    with c2:
        paper("Disputed", items(sm.disputed))
    with c3:
        paper("Missing", items(sm.missing))


# ---------------------------------------------------------------- Empathy & Repair Studio

def _rewrite_tab():
    st.write("Type a message you're tempted to send. Evrithon suggests a calmer version that still says what you mean.")
    samples = demo_data()["rewrite"]
    choice = st.selectbox("Or pick an example", ["(type your own)"] + samples, key="emp_pick")
    if st.button("Use this example") and choice != "(type your own)":
        st.session_state["emp_msg"] = choice
    st.text_area("Your message", key="emp_msg", height=90)
    if st.button("Suggest a kinder version", type="primary"):
        with st.spinner("Rewriting..."):
            st.session_state["emp_rewrite"] = rewrite(st.session_state.get("emp_msg", ""), provider())
    outcome = st.session_state.get("emp_rewrite")
    if outcome is not None:
        if not outcome.ok:
            st.error(outcome.message)
        else:
            show_outcome_top(outcome)
            r = outcome.result
            original = " ".join(st.session_state.get("emp_msg", "").split())
            left, right = st.columns(2, gap="large")
            with left:
                st.markdown("**Before · what you were going to send**")
                show_iphone_chat(build_chat_model(f"You: {original}", viewer="You", group_name="Original"), show_caption=False)
            with right:
                st.markdown("**After · suggested, not sent**")
                show_iphone_chat(build_chat_model(f"You: {r.rewrite}", viewer="You", group_name="Suggested, not sent"), show_caption=False)
            paper("What changed", f"<p><b>What you were really trying to say:</b> {E(r.intent_kept)}</p>{items(r.what_changed)}"
                                  f"<p><b>Why it helps:</b> {E(r.why_it_helps)}</p>")
            st.caption("It's a suggestion, you decide. Nothing is sent anywhere. Sometimes the best option is to pause and not send anything.")


def empathy():
    st.title("💛 Empathy & Repair Studio")
    tab1, tab2, tab3 = st.tabs(["✍️ Rewrite kindly", "👀 See other views", "🎮 What would you do?"])
    with tab1:
        _rewrite_tab()
    with tab2:
        empathy_page.perspective_tab()
    with tab3:
        empathy_page.scenario_tab()
    st.info("Evrithon never suggests revenge or public shaming. If you're the one being hurt, it is **not** your job "
            "to fix it alone - a trusted adult can help.")
