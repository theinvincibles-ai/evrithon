"""
app.py - The front door of Evrithon. Run it with:   streamlit run app.py

This file only sets up the page, the sidebar and the menu.
Each module's screen lives in the views/ folder.
"""

import streamlit as st

import config
from services.llm_provider import health_check
from ui import styles_new
from views import theme
from views_new import case_studio, info, tools

st.set_page_config(page_title="Evrithon", page_icon="🌊", layout="wide")
theme.inject()


def run_accuracy_check():
    from core.accuracy import report_markdown, run_accuracy
    from services.llm_provider import get_provider
    live = None if st.session_state.get("force_offline") else get_provider()
    if live is None:
        st.warning("The live AI is off (offline mode or no key), so this would only test the word rules.")
    bar = st.progress(0.0, text="Reading the test chats...")
    # The 50 NEW chats the rules were never tuned on, so the number is a fair test.
    rows = run_accuracy(live, progress=lambda done, total: bar.progress(done / total, text=f"Chat {done} of {total}"),
                        dataset="heldout")
    bar.empty()
    report = report_markdown(rows, live=live is not None, dataset="heldout")
    if live is not None:
        offline_rows = run_accuracy(None, dataset="heldout")
        ok = sum(1 for r in offline_rows if r[4])
        report = (f"**Offline word rules on the same 50 chats: {ok}/{len(offline_rows)}** "
                  f"({round(100 * ok / len(offline_rows))}%), for comparison.\n\n") + report
    st.session_state["accuracy_report"] = report


def sidebar():
    with st.sidebar:
        st.markdown(theme.brand(), unsafe_allow_html=True)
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
            st.markdown("In live mode, the text you type (after phone numbers, emails, links, handles and IDs are hidden, "
                        "and each sender's name is swapped for Person A, Person B...) "
                        "is sent to Google's Gemini service to be analysed. Simulations and comparisons run "
                        "inside Evrithon and are not sent anywhere. Evrithon does not save or log your text.")

        if st.button("🔌 Test AI connection", use_container_width=True,
                     help="Makes one tiny AI call and tells you if it works, or exactly why not. Your key is never shown."):
            with st.spinner("Asking the AI..."):
                ok, message = health_check()
            (st.success if ok else st.error)(message)
        if st.button("⚡ Get examples ready for a demo", use_container_width=True,
                     help="Before judging: Gemini reads all 9 example chats now, so during the demo they open instantly "
                          "with the AI reading. Takes about a minute."):
            from views.common import provider as current_provider
            from views_new.home import warm_up_examples
            if current_provider() is None:
                st.warning("The live AI is off (offline mode or no key), so there is nothing to get ready.")
            else:
                bar = st.progress(0.0, text="Reading the examples...")
                ready, total = warm_up_examples(lambda done, total: bar.progress(done / total, text=f"Example {done} of {total}"))
                bar.empty()
                (st.success if ready == total else st.warning)(
                    f"{ready} of {total} examples are ready with the AI reading."
                    + ("" if ready == total else " Press again to retry the rest (Gemini may be busy)."))
        if st.button("📊 Run accuracy check", use_container_width=True,
                     help="Reads 50 new made-up test chats (English and Hinglish) with the live AI, shows how many it got right, and compares with the offline rules. Takes 2 to 4 minutes."):
            run_accuracy_check()
        if st.button("🧹 Clear session", use_container_width=True,
                     help="Wipe everything you typed and all results from this session."):
            for key in list(st.session_state.keys()):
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

styles_new.inject()
pages = {
    "Explore": [st.Page(case_studio.show, title="Case Studio", icon="🧭", url_path="case", default=True)],
    "Toolbox (explore each tool)": [
        st.Page(tools.context, title="Context Intelligence", icon="🔍", url_path="context"),
        st.Page(tools.ripple, title="Ripple Simulator", icon="🌊", url_path="ripple"),
        st.Page(tools.rumour, title="Rumour Mutation Tracker", icon="🧬", url_path="rumour"),
        st.Page(tools.mirror, title="AI Integrity Mirror", icon="🪞", url_path="mirror"),
        st.Page(tools.empathy, title="Empathy & Repair Studio", icon="💛", url_path="empathy"),
    ],
    "Learn more": [
        st.Page(info.about, title="About Evrithon", icon="ℹ️", url_path="about"),
        st.Page(info.how_to, title="How to use it", icon="📖", url_path="how-to"),
        st.Page(info.safety, title="Safety and Trust", icon="🛡️", url_path="safety"),
        st.Page(info.support, title="Help and Support", icon="🆘", url_path="help"),
    ],
}
styles_new.appbar()
st.navigation(pages).run()
st.divider()
st.caption("Evrithon is a learning tool, not a crisis service. If someone is in danger, tell a trusted adult or call 112 (India). "
           "Use made-up names. Nothing you type is saved.")
