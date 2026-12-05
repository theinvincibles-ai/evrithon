"""ui/styles_new.py - Extra CSS for the NEW UI only. Every class starts with evn- so it can't leak into Classic."""

import streamlit as st

CSS = """
<style>
.evn-paper{background:#f7f4ee;color:#1d2733;border-radius:16px;padding:18px 20px;border:1px solid #d9d2c3;
           font-family:'Inter',system-ui,sans-serif;font-size:.95rem;line-height:1.5}
.evn-paper section{padding:8px 0;border-bottom:1px solid #e3ddcf}
.evn-paper section:last-child{border-bottom:0}
.evn-paper h4{margin:0 0 4px;font-family:'Space Grotesk',system-ui,sans-serif;font-size:.8rem;letter-spacing:.08em;
              text-transform:uppercase;color:#52606d}
.evn-paper ul{margin:4px 0 0;padding-left:1.1rem}
.evn-paper li{margin:2px 0}
.evn-none{color:#52606d;margin:4px 0 0}
@media (prefers-reduced-motion: reduce){*{animation:none !important;transition:none !important}}
:focus-visible{outline:3px solid #2ec4b6;outline-offset:2px}
</style>
"""


def inject():
    st.markdown(CSS, unsafe_allow_html=True)
