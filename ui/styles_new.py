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
.evn-appbar{display:flex;align-items:center;justify-content:flex-start;padding:4px 8px;margin:0 0 6px;
            background:#0b1a2b;border-bottom:1px solid #24415f}
.evn-appbar img{height:62px;width:auto;display:block}
/* Keep the logo bar fixed under Streamlit's top strip while the page scrolls */
[data-testid="stHeader"]{background:#0b1a2b !important}
div[data-testid="stElementContainer"]:has(.evn-appbar){position:sticky;top:3.6rem;z-index:990;background:#0b1a2b}
@media (max-width:600px){.evn-appbar img{height:40px}}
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
.evn-coach{border:1.5px solid #2ec4b6;background:linear-gradient(180deg,#123137 0%,#112640 65%);border-radius:16px;padding:16px 20px;margin:12px 0}
.evn-coach.off{border-color:#6b7a8c;background:#17212e}
.evn-coach h3{margin:0 0 8px;font-family:'Space Grotesk',system-ui,sans-serif;font-size:1.15rem}
.evn-coach h4{margin:14px 0 6px;font-size:.95rem}
.evn-coach ul{margin:4px 0 0;padding-left:1.2rem}.evn-coach li{margin:4px 0;line-height:1.45}
.evn-bar{display:flex;height:24px;border-radius:7px;overflow:hidden;border:1px solid #24415f;background:#0d1b2e}
.evn-bar div{display:flex;align-items:center;justify-content:center;font-size:.75rem;font-weight:700;color:#0b1220;min-width:0}
.evn-bar-key{display:flex;flex-wrap:wrap;gap:4px 14px;font-size:.78rem;color:#b9c9d8;margin-top:6px}
.evn-bar-key i{display:inline-block;width:10px;height:10px;border-radius:2px;margin-right:5px;vertical-align:-1px}
.evn-next{background:#0f2a2c;border:1px dashed #2a7d74;border-radius:10px;padding:10px 14px;margin-top:12px}
.evn-coach.off .evn-next{background:#1d2532;border-color:#4b5563}
.evn-coach .foot{font-size:.78rem;color:#9fb0c6;margin-top:10px}
</style>
"""


def inject_more():
    st.markdown(MORE, unsafe_allow_html=True)


def appbar():
    """The Evrithon logo, fixed at the top of every New UI page."""
    import base64
    from pathlib import Path
    path = Path(__file__).resolve().parent.parent / "assets" / "evrithon-logo.png"
    try:
        data = base64.b64encode(path.read_bytes()).decode()
        logo = f"<img src='data:image/png;base64,{data}' alt='Evrithon: Think, Check, Care, Respond'>"
    except OSError:      # logo file missing: fall back to the text name so the app never breaks
        logo = "<b style='font-size:1.3rem'>Evrithon</b>"
    st.markdown(f"<div class='evn-appbar' role='banner'>{logo}</div>", unsafe_allow_html=True)
