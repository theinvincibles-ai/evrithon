"""
app.py - The front door of Evrithon. Run it with:   streamlit run app.py

This file only sets up the page, the sidebar and the menu.
Each module's screen lives in the views/ folder.
"""

import streamlit as st

import config
from services.llm_provider import health_check
from ui import styles_new
from views import case_page, context_page, empathy_page, mirror_page, mutation_page, ripple_page, theme
from views_new import case_studio, tools

UI_OPTIONS = ["New UI", "Classic UI"]

st.set_page_config(page_title="Evrithon", page_icon="🌊", layout="wide")
theme.inject()


def run_accuracy_check():
    from core.accuracy import report_markdown, run_accuracy
    from services.llm_provider import get_provider
    live = None if st.session_state.get("force_offline") else get_provider()
    if live is None:
        st.warning("The live AI is off (offline mode or no key), so this would only test the word rules.")
    bar = st.progress(0.0, text="Reading the test chats...")
    rows = run_accuracy(live, progress=lambda done, total: bar.progress(done / total, text=f"Chat {done} of {total}"))
    bar.empty()
    st.session_state["accuracy_report"] = report_markdown(rows, live=live is not None)


def sidebar():
    with st.sidebar:
        st.markdown(theme.brand(), unsafe_allow_html=True)
        st.segmented_control("Interface", UI_OPTIONS, default="New UI", key="ui_choice",
                             help="Switch any time. Your case stays exactly where it is.")
        if st.session_state.get("ui_choice") is None:   # clicking the selected option again clears it
            st.session_state["ui_choice"] = "New UI"

        has_key = bool(config.get_api_key())
        st.toggle("Use offline mode (no AI)", key="force_offline",
                  help="Turn this on to show how Evrithon works without internet or AI.")
        if has_key and not st.session_state.get("force_offline"):
            st.success("🤖 Live AI: Google Gemini")
        elif has_key:
            st.warning("📏 Offline mode (switched on by you)")
        else:
            st.warning("📏 Offline mode - no Gemini key found")

        st.info("🔒 **Privacy:** use made-up names. Don't type real names, phone numbers, addresses, "
                "passwords or school IDs. Nothing you type is saved by Evrithon.")
        with st.expander("What is sent to the AI?"):
            st.markdown("In live mode, the text you type (after phone numbers, emails, links and IDs are hidden) "
                        "is sent to Google's Gemini service to be analysed. Simulations and comparisons run "
                        "inside Evrithon and are not sent anywhere. Evrithon does not save or log your text.")

        if st.button("🔌 Test AI connection", use_container_width=True,
                     help="Makes one tiny AI call and tells you if it works, or exactly why not. Your key is never shown."):
            with st.spinner("Asking the AI..."):
                ok, message = health_check()
            (st.success if ok else st.error)(message)
        if st.button("📊 Run accuracy check", use_container_width=True,
                     help="Reads 20 made-up test chats with the live AI and shows how many it got right. Takes about a minute."):
            run_accuracy_check()
        if st.button("🧹 Clear session", use_container_width=True,
                     help="Wipe everything you typed and all results from this session."):
            for key in list(st.session_state.keys()):
                if key != "ui_choice":   # keep the chosen interface
                    del st.session_state[key]
            st.session_state["just_cleared"] = True
            st.rerun()
        if st.session_state.get("accuracy_report"):
            with st.expander("Accuracy result", expanded=True):
                st.markdown(st.session_state["accuracy_report"])
        if st.session_state.pop("just_cleared", False):
            st.success("Session cleared.")
        st.caption("Evrithon is a learning tool, not a crisis service. If someone is in danger, tell a trusted adult "
                   "or call 112 (India).")


sidebar()

new_ui = st.session_state.get("ui_choice", "New UI") == "New UI"
if new_ui:
    styles_new.inject()
case_screen = case_studio.show if new_ui else case_page.show

t = tools if new_ui else None
pages = {
    "Case Studio": [st.Page(case_screen, title="Case Studio", icon="🧭", url_path="case", default=True)],
    "Toolbox (explore each tool)": [
        st.Page(t.context if t else context_page.show, title="Context Intelligence", icon="🔍", url_path="context"),
        st.Page(t.ripple if t else ripple_page.show, title="Ripple Simulator", icon="🌊", url_path="ripple"),
        st.Page(t.rumour if t else mutation_page.show, title="Rumour Mutation Tracker", icon="🧬", url_path="rumour"),
        st.Page(t.mirror if t else mirror_page.show, title="AI Integrity Mirror", icon="🪞", url_path="mirror"),
        st.Page(t.empathy if t else empathy_page.show, title="Empathy & Repair Studio", icon="💛", url_path="empathy"),
    ],
}
if new_ui:
    styles_new.appbar()
st.navigation(pages).run()
