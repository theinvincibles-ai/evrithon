"""views_new/home.py - The New UI start screen: three scenario cards, or bring your own chat."""

import html

import streamlit as st

from core import case_flow
from views import case_page, theme
from views.common import provider

E = html.escape
ICONS = {"The Trip Group": "🚌", "The Game Chat": "🎮", "The Quiet Classmate": "🤫", "The Birthday Party Rumour": "🎂",
         "The Fake Meme": "🖼️", "The Locker Rumour": "🔒", "The Embarrassing Video": "🎬",
         "The Group Project Pressure": "📚", "The Lunch Table": "🍽️"}
THEMES = {"The Trip Group": "Rumour + exclusion", "The Game Chat": "Bullying in games", "The Quiet Classmate": "Someone may need help",
          "The Birthday Party Rumour": "Rumour", "The Fake Meme": "Rumour + fake account", "The Locker Rumour": "Rumour + exclusion",
          "The Embarrassing Video": "Rumour + shared video", "The Group Project Pressure": "Pressure", "The Lunch Table": "Exclusion"}
BLURBS = {
    "The Birthday Party Rumour": "A story that a party was cancelled spreads, but nobody checked.",
    "The Fake Meme": "A meme is blamed on someone, and the retellings get bigger.",
    "The Locker Rumour": "A classmate is accused of taking money and left out of the study group.",
    "The Embarrassing Video": "A video of a fall is passed round and the story grows.",
    "The Group Project Pressure": "A classmate is pushed to do someone else's work.",
    "The Lunch Table": "A student is told there is no space at the table.",
    "The Trip Group": "A rumour and an exclusion in a class trip chat.",
    "The Game Chat": "Jokes that may have gone too far during game night.",
    "The Quiet Classmate": "A classmate has gone quiet. What can a bystander do?",
}


# Gemini's readings of the built-in EXAMPLE chats (made-up sample data, the same for everyone), kept while the app runs.
# The first visitor waits for Gemini once; after that the example opens instantly with the AI reading.
# Chats a student types are never stored here.
EXAMPLE_READINGS = {}


def _start(demo):
    llm = provider()
    saved = EXAMPLE_READINGS.get(demo["conversation"]) if llm is not None else None
    case, outcome = case_flow.start_case(demo["conversation"], demo["context"], demo["other_side"],
                                         None if saved is not None else llm, ai_later=True)
    if case is not None and saved is not None:
        case["analysis"] = saved
    if case is None:
        st.error(outcome.message)
        return
    case["viewer"] = demo.get("viewer")
    st.session_state.update({"case": case, "case_step": 0, "case_text": demo["conversation"],
                             "case_ctx": demo["context"], "case_other": demo["other_side"]})
    st.rerun()


def welcome():
    """A one-time card for first-time visitors. 'Got it' hides it for this session."""
    if st.session_state.get("welcomed"):
        return
    with st.container(border=True):
        st.markdown("**New here?** Pick a made-up story below, or open *Bring your own conversation*. "
                    "Use the sidebar menu **Learn more** for About, How to use it, Safety and Trust, and Help and Support.")
        st.button("Got it", key="welcome_ok", on_click=lambda: st.session_state.update(welcomed=True))


def show():
    st.markdown("<div class='evr-hero'><h1>What really happened here, and what could happen next?</h1></div>",
                unsafe_allow_html=True)
    st.write("Pick a made-up story to explore, or bring your own chat. Evrithon helps you **understand** it, **trace** how far "
             "it could spread, watch the rumour **evolve**, **question** the AI, and **repair** with a kinder reply.")
    st.markdown(theme.badge("AI reads and explains") + " " + theme.badge("Rules do the numbers", "rules") + " "
                + theme.badge("Nothing is saved", "warm"), unsafe_allow_html=True)
    st.write("")
    welcome()
    demos = case_page.demo_cases()
    for start in range(0, len(demos), 3):
        for col, demo in zip(st.columns(3), demos[start:start + 3]):
            _card(col, demo)
    with st.expander("Or bring your own conversation"):
        case_page.start_screen()


def _card(col, demo):
    with col, st.container(border=True):
        st.markdown(f"#### {ICONS.get(demo['name'], '💬')} {E(demo['name'])}")
        st.caption(THEMES.get(demo["name"], ""))
        st.write(BLURBS.get(demo["name"], ""))
        if st.button("Open this case", key=f"home_{demo['name']}", type="primary", use_container_width=True):
            with st.spinner("Reading the conversation..."):
                _start(demo)


def warm_up_examples(progress=None):
    """
    Demo-proofing: read every example chat with Gemini NOW (before judging), so during the demo each example
    opens instantly with the AI reading and no live AI call. Returns (ready, total).
    """
    from engines.context_analyzer import analyse
    llm = provider()
    demos = case_page.demo_cases()
    ready = 0
    for number, demo in enumerate(demos, 1):
        if demo["conversation"] not in EXAMPLE_READINGS and llm is not None:
            outcome = analyse(demo["conversation"], demo["context"], llm)
            if outcome.ok and outcome.source == "ai":
                EXAMPLE_READINGS[demo["conversation"]] = outcome
        ready += demo["conversation"] in EXAMPLE_READINGS
        if progress:
            progress(number, len(demos))
    return ready, len(demos)
