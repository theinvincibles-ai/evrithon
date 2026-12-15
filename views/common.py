"""
views/common.py - Small helpers that every page uses, so all pages look and behave the same.
"""

import json
from pathlib import Path

import streamlit as st

from core.schemas import CATEGORIES
from services.llm_provider import get_provider

DATA = Path(__file__).resolve().parent.parent / "data"


@st.cache_data
def demo_data():
    with open(DATA / "demo_scenarios.json", encoding="utf-8") as file:
        return json.load(file)


def provider():
    """The AI provider, or None if we're offline. The user can switch AI off in the sidebar."""
    if st.session_state.get("force_offline"):
        return None
    return get_provider(st.session_state)


def source_badge(outcome):
    """Show clearly WHERE a result came from: live AI or offline rules."""
    if outcome.source == "ai":
        st.success(f"🤖 **AI-generated analysis** - Google Gemini (`{outcome.model}`). AI can make mistakes; "
                   "think about it, don't just trust it.")
    else:
        st.warning("📏 **Offline rules (not AI)** - simple word-pattern rules. Much less accurate than the AI. "
                   + (f"Reason: {outcome.ai_error}" if outcome.ai_error else ""))


def show_warnings(outcome):
    for warning in outcome.warnings:
        st.info("🔒 " + warning)
    if outcome.safety_problems:
        st.info("🛡️ Evrithon's safety filter removed part of the answer (" + ", ".join(outcome.safety_problems) + ").")


def show_escalation(escalation):
    if not escalation:
        return
    if escalation.get("level") == "urgent":
        st.error("🆘 **This might need help from a trusted adult right now.** " + escalation["message"])
    elif escalation.get("level") == "support":
        st.warning("💛 " + escalation["message"])


def show_outcome_top(outcome):
    show_escalation(outcome.escalation)
    source_badge(outcome)
    show_warnings(outcome)


def category_label(category_id):
    return CATEGORIES.get(category_id, category_id)


def bullet_list(items):
    if items:
        st.markdown("\n".join(f"- {item}" for item in items))
    else:
        st.caption("Nothing listed.")


def how_it_works(text):
    with st.expander("💡 How this works"):
        st.markdown(text)
