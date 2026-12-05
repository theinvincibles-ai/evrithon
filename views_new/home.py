"""views_new/home.py - The New UI start screen: three scenario cards, or bring your own chat."""

import html

import streamlit as st

from core import case_flow
from views import case_page, theme
from views.common import provider

E = html.escape
ICONS = {"The Trip Group": "🚌", "The Game Chat": "🎮", "The Quiet Classmate": "🤫"}
BLURBS = {
    "The Trip Group": "A rumour and an exclusion in a class trip chat.",
    "The Game Chat": "Jokes that may have gone too far during game night.",
    "The Quiet Classmate": "A classmate has gone quiet. What can a bystander do?",
}


def _start(demo):
    case, outcome = case_flow.start_case(demo["conversation"], demo["context"], demo["other_side"], provider())
    if case is None:
        st.error(outcome.message)
        return
    case["viewer"] = demo.get("viewer")
    st.session_state.update({"case": case, "case_step": 0, "case_text": demo["conversation"],
                             "case_ctx": demo["context"], "case_other": demo["other_side"]})
    st.rerun()


def show():
    st.markdown("<div class='evr-hero'><h1>What really happened here, and what could happen next?</h1></div>",
                unsafe_allow_html=True)
    st.write("Pick a made-up story to explore, or bring your own chat. Evrithon helps you **understand** it, **trace** how far "
             "it could spread, watch the rumour **evolve**, **question** the AI, and **repair** with a kinder reply.")
    st.markdown(theme.badge("AI reads and explains") + " " + theme.badge("Rules do the numbers", "rules") + " "
                + theme.badge("Nothing is saved", "warm"), unsafe_allow_html=True)
    st.write("")
    demos = case_page.demo_cases()
    cols = st.columns(len(demos))
    for col, demo in zip(cols, demos):
        with col, st.container(border=True):
            st.markdown(f"#### {ICONS.get(demo['name'], '💬')} {E(demo['name'])}")
            st.write(BLURBS.get(demo["name"], ""))
            if st.button("Open this case", key=f"home_{demo['name']}", type="primary", use_container_width=True):
                with st.spinner("Reading the conversation..."):
                    _start(demo)
    with st.expander("Or bring your own conversation"):
        case_page.start_screen()
