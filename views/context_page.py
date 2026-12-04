"""views/context_page.py - Screen for Module A: Context Intelligence."""

import streamlit as st

from engines.context_analyzer import analyse
from views.common import (bullet_list, category_label, demo_data, how_it_works, provider, show_outcome_top)

LEVEL_STYLE = {
    "okay": ("🟢", "Looks okay"),
    "unclear": ("⚪", "Unclear - needs more context"),
    "concerning": ("🟠", "Some concerning signs"),
    "serious": ("🔴", "Serious - consider getting help"),
}


def load_sample():
    sample = next(s for s in demo_data()["context"] if s["name"] == st.session_state["ctx_sample"])
    st.session_state["ctx_text"] = sample["conversation"]
    st.session_state["ctx_extra"] = sample["context"]
    st.session_state.pop("ctx_outcome", None)


def show():
    st.title("🔍 Context Intelligence")
    st.write("Paste one message or a short conversation (one message per line, like `Riya: hello`). "
             "Evrithon explains what **might** be happening - and what it **can't** know.")

    names = [s["name"] for s in demo_data()["context"]]
    col1, col2 = st.columns([3, 1])
    col1.selectbox("Try a made-up example", names, key="ctx_sample")
    col2.write("")
    col2.button("Load example", on_click=load_sample, use_container_width=True)

    st.text_area("Conversation", key="ctx_text", height=160,
                 placeholder="Neil: don't add Arjun to the group\nKabir: ok lol")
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
            show_result(outcome)

    how_it_works("""
1. **Safety first (code):** phone numbers, emails and IDs are hidden. Danger words (like self-harm or threats) are
   checked by fixed rules, so the help message appears even with no internet.
2. **AI reading (Gemini):** the chat is sent between clear markers, with strict rules: only use real evidence,
   don't call anyone a bully from one message, don't diagnose, and say what's missing.
3. **Checking the answer (code):** the AI's answer must fit a fixed form (a *schema*). Then a safety filter removes
   any insult, threat or diagnosis before you see it.
4. **No internet?** Simple word rules give a rough, clearly labelled offline answer.
""")


def show_result(outcome):
    result = outcome.result
    show_outcome_top(outcome)
    icon, label = LEVEL_STYLE.get(result.overall_level, LEVEL_STYLE["unclear"])
    st.subheader(f"{icon} {label}")
    st.write(result.summary)

    if result.categories:
        st.markdown("**Possible signs found** (these are possibilities, not verdicts):")
        for finding in result.categories:
            with st.container(border=True):
                st.markdown(f"**{category_label(finding.category)}** · confidence: `{finding.confidence}`")
                if finding.evidence:
                    st.markdown(f"> {finding.evidence}")
                if finding.reason:
                    st.caption(finding.reason)

    left, right = st.columns(2)
    with left:
        st.markdown("**✅ What the text actually shows**")
        bullet_list(result.observed_facts)
        st.markdown("**🚫 Assumptions to avoid**")
        bullet_list(result.assumptions_to_avoid)
        st.markdown("**❓ Missing context**")
        bullet_list(result.missing_context)
    with right:
        st.markdown("**🎯 How sure is this?**")
        st.write(result.uncertainty or "Not stated.")
        st.markdown("**🌊 Possible impact**")
        st.write(result.possible_impact or "Not stated.")
        st.markdown("**👣 Kind next steps**")
        bullet_list(result.next_steps)
    if result.trusted_adult_suggested or outcome.escalation.get("level") != "none":
        st.info("🧑‍🏫 Talking to a trusted adult (parent, teacher or school counsellor) could help here.")
