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
    st.markdown(MORE, unsafe_allow_html=True)


MORE = """
<style>
.evn-appbar{display:flex;align-items:center;gap:12px;padding:8px 14px;margin:-10px 0 14px;border:1px solid #24415f;
            border-radius:14px;background:linear-gradient(90deg,#112640,#0f2238)}
.evn-appbar svg{width:34px;height:34px;flex-shrink:0}
.evn-appbar b{font-family:'Space Grotesk',system-ui,sans-serif;font-size:1.25rem;letter-spacing:-.01em;color:#e6f0f7}
.evn-appbar span{display:block;font-size:.78rem;color:#8fa7bd;margin-top:-2px}
.evn-chain{background:#0f2238;border:1px solid #24415f;border-left:4px solid #2ec4b6;border-radius:10px;padding:8px 12px;margin:2px 0 12px;font-size:.88rem;color:#cfe0ee}
.evn-chain b{color:#2ec4b6;font-size:.7rem;letter-spacing:.08em;text-transform:uppercase;display:block;margin-bottom:2px}
.evn-legend{display:flex;flex-wrap:wrap;gap:6px 14px;font-size:.78rem;color:#cfe0ee;margin:4px 0 6px}
.evn-legend i{display:inline-block;width:11px;height:11px;border-radius:50%;margin-right:5px;vertical-align:-1px}
.evn-story{margin:6px 0 8px;padding-left:1.1rem;font-size:.92rem;line-height:1.45}
.evn-story li{margin:5px 0}.evn-story li.later{opacity:.4}.evn-story li.now{background:#16324f;border-radius:8px;padding:3px 6px;margin-left:-6px}
.evn-head{margin:4px 0 10px}
.evn-tag{font-size:.72rem;letter-spacing:.08em;text-transform:uppercase;font-weight:600;color:#8fa7bd}
.evn-tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(120px,1fr));gap:10px;margin:6px 0 12px}
.evn-tile{background:#112640;border:1px solid #24415f;border-radius:14px;padding:12px 14px}
.evn-tile b{display:block;font-family:'Space Grotesk',system-ui,sans-serif;font-size:1.7rem;line-height:1.1}
.evn-tile span{font-size:.8rem;color:#8fa7bd}
.evn-tile.risk b{color:#ff8a80}.evn-tile.ok b{color:#2ec4b6}.evn-tile.warn b{color:#ffd166}
.evn-ver{background:#112640;border:1px solid #24415f;border-radius:14px;padding:12px 14px;height:100%}
.evn-ver h5{margin:0 0 6px;font-size:.75rem;letter-spacing:.08em;text-transform:uppercase;color:#8fa7bd}
.evn-ver p{margin:0 0 8px;font-size:.95rem;line-height:1.45}
.evn-chip{display:inline-block;font-size:.72rem;font-weight:600;padding:3px 8px;border-radius:999px;border:1px solid #ffd166;color:#ffd166;margin:2px 4px 0 0}
.evn-chip.t{border-color:#2ec4b6;color:#2ec4b6}
.evn-sheet{background:#f7f4ee;color:#1d2733;border-radius:16px;padding:22px 24px;border:1px solid #d9d2c3;font-size:.95rem;line-height:1.5}
.evn-sheet h3{margin:0 0 4px;font-family:'Space Grotesk',system-ui,sans-serif;color:#1d2733}
.evn-sheet h4{margin:14px 0 4px;font-size:.78rem;letter-spacing:.08em;text-transform:uppercase;color:#52606d}
.evn-sheet .big{font-family:'Space Grotesk',system-ui,sans-serif;font-size:2rem;font-weight:700}
.evn-sheet .good{color:#0b7f75}
.evn-note{font-size:.8rem;color:#52606d;margin-top:10px}
</style>
"""


def inject_more():
    st.markdown(MORE, unsafe_allow_html=True)


def appbar():
    """The app name and tagline at the top of every New UI page."""
    from views import theme
    st.markdown(f"<div class='evn-appbar' role='banner'>{theme.LOGO}<div><b>Evrithon</b>"
                "<span>See the impact. Trace the spread. Choose a better response.</span></div></div>", unsafe_allow_html=True)
