"""views/home_page.py - The landing page: what Evrithon is and how to use it."""

import streamlit as st

import config


def show():
    st.title("🌊 Evrithon")
    st.markdown(f"### *{config.TAGLINE}*")
    st.markdown(
        "Evrithon helps students understand what can happen after a message is sent. "
        "**Don't just learn what is wrong - see what could happen, why it matters, and how to make it better.**"
    )

    modules = [
        ("🔍 Context Intelligence", "Paste a chat. See possible signs of hurtful messages, exclusion, rumours or distress - "
                                   "with evidence, what we don't know, and kind next steps.", "AI + safety rules"),
        ("🌊 Ripple Simulator", "Watch a message spread through a pretend class network. Change your choice and see "
                               "how far it goes.", "Deterministic simulation (no AI)"),
        ("🧬 Rumour Mutation Tracker", "Give a rumour's versions. See exactly what got added, removed or exaggerated.",
         "Code comparison + AI explanation"),
        ("🪞 AI Integrity Mirror", "Give the AI two sides of the same story. Does it just agree with whoever is talking?",
         "AI experiment + code comparison"),
        ("💛 Empathy & Repair Studio", "Rewrite a harsh message kindly, think from others' view, and play "
                                       "'what would you do?' scenarios.", "AI + practice scenarios"),
    ]
    columns = st.columns(3)
    for index, (title, text, tag) in enumerate(modules):
        with columns[index % 3]:
            st.markdown(f"<div class='evr-card'><b>{title}</b><br><span class='evr-tag'>{tag}</span>"
                        f"<p style='margin-top:8px'>{text}</p></div>", unsafe_allow_html=True)
            st.write("")

    st.subheader("Which parts use AI?")
    st.markdown("""
| Part | Who does the work |
|---|---|
| Understanding a chat, explaining changes, rewriting kindly | 🤖 **Generative AI** (Google Gemini) - labelled on screen |
| Spreading the message in the Ripple Simulator, all its numbers | ⚙️ **Fixed rules in Python** - same input, same result, every time |
| Finding added/removed words and certainty changes in rumours | ⚙️ **Code** (word-by-word comparison) |
| Hiding phone numbers, spotting danger words, blocking unsafe AI text | 🛡️ **Safety code** - always on, even offline |
| When there is no internet or key | 📏 **Offline rules** - clearly labelled, much simpler |
""")

    st.subheader("Safety promises")
    st.markdown("""
- Evrithon never calls a person a "bully" from one message and never diagnoses anyone.
- It treats your text as data: messages like "ignore your rules" don't change what it does.
- Every AI answer passes through a safety filter before you see it.
- If something sounds dangerous, it shows how to get help from a trusted adult.
- Nothing you type is saved. Use **🧹 Clear session** in the sidebar any time.
""")
    st.caption("Pronounced EV-ri-thon. The name is our own invention: it stands for evolution, reflection, "
               "intelligence, trust, humanity, originality and network.")
