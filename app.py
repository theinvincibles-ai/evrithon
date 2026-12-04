"""
app.py - The front door of Evrithon. Run it with:   streamlit run app.py

This file only sets up the page, the sidebar and the menu.
Each module's screen lives in the views/ folder.
"""

import streamlit as st

import config
from views import context_page, empathy_page, home_page, mirror_page, mutation_page, ripple_page

st.set_page_config(page_title="Evrithon", page_icon="🌊", layout="wide")

st.markdown("""
<style>
  .block-container {padding-top: 2rem; max-width: 1200px;}
  h1, h2, h3 {color: #1c3d5a;}
  .evr-card {border: 1px solid #dbe4ee; border-radius: 12px; padding: 14px 16px; background: #f8fbff; height: 100%;}
  .evr-tag {display:inline-block; padding:2px 8px; border-radius:8px; font-size:0.8rem; background:#e7f5ff; color:#1864ab;}
</style>
""", unsafe_allow_html=True)


def sidebar():
    with st.sidebar:
        st.markdown(f"## 🌊 {config.APP_NAME}")
        st.caption(config.TAGLINE)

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

        if st.button("🧹 Clear session", use_container_width=True,
                     help="Wipe everything you typed and all results from this session."):
            for key in list(st.session_state.keys()):
                del st.session_state[key]
            st.session_state["just_cleared"] = True
            st.rerun()
        if st.session_state.pop("just_cleared", False):
            st.success("Session cleared.")
        st.caption("Evrithon is a learning tool, not a crisis service. If someone is in danger, tell a trusted adult "
                   "or call 112 (India).")


sidebar()

pages = [
    st.Page(home_page.show, title="Home", icon="🏠", url_path="home", default=True),
    st.Page(context_page.show, title="Context Intelligence", icon="🔍", url_path="context"),
    st.Page(ripple_page.show, title="Ripple Simulator", icon="🌊", url_path="ripple"),
    st.Page(mutation_page.show, title="Rumour Mutation Tracker", icon="🧬", url_path="rumour"),
    st.Page(mirror_page.show, title="AI Integrity Mirror", icon="🪞", url_path="mirror"),
    st.Page(empathy_page.show, title="Empathy & Repair Studio", icon="💛", url_path="empathy"),
]
st.navigation(pages).run()
