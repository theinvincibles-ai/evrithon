"""
views_new/tools.py - Toolbox pages in the NEW look.

Context Intelligence is fully redesigned (iPhone chat + evidence panel). The other four tools keep
their Classic screens inside the new shell (same logic, shared new styling) - reported as partial.
"""

import streamlit as st

from core.message_model import build_chat_model
from engines.context_analyzer import analyse
from services.local_fallback import split_messages
from views import context_page, empathy_page, mirror_page, mutation_page, ripple_page, theme
from views.common import demo_data, how_it_works, provider, show_outcome_top
from views.iphone_chat import show_iphone_chat
from views_new.case_studio import evidence_panel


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


def _wrap(classic_show):
    def page():
        classic_show()
    return page


ripple = _wrap(ripple_page.show)
rumour = _wrap(mutation_page.show)
mirror = _wrap(mirror_page.show)
empathy = _wrap(empathy_page.show)
