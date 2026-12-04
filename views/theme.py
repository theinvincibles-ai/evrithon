"""
views/theme.py - The look of Evrithon: colours, fonts and small HTML building blocks.

Colour meaning:  teal = analysis and safety,  amber = kindness and repair,  coral = spread and risk.
IMPORTANT: any text typed by the user goes through html.escape() before it is put in HTML,
so nobody can sneak code into the page.
"""

import html

import streamlit as st

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Space+Grotesk:wght@500;600;700&display=swap');
:root{--teal:#2ec4b6;--warm:#ffb86b;--danger:#ff6b6b;--warn:#ffd166;--surface:#112640;--surface2:#163153;
      --line:#24415f;--muted:#8fa7bd;--idle:#2b4562;}
html, body, [class*="css"], .stMarkdown, .stTextArea textarea, .stTextInput input{font-family:'Inter',system-ui,sans-serif;}
h1,h2,h3,h4{font-family:'Space Grotesk',system-ui,sans-serif !important;letter-spacing:-.01em;}
.block-container{padding-top:2.2rem;max-width:1120px;}
[data-testid="stSidebar"]{border-right:1px solid var(--line);}
div[data-testid="stVerticalBlockBorderWrapper"]{border-radius:14px;}

.evr-brand{display:flex;gap:10px;align-items:center;font-family:'Space Grotesk';font-weight:700;font-size:1.35rem;}
.evr-brand svg{width:34px;height:34px;flex-shrink:0;}
.evr-sub{color:var(--muted);font-size:.8rem;margin-top:-2px;font-weight:400;font-family:'Inter';}
.evr-tag{font-size:.72rem;letter-spacing:.08em;text-transform:uppercase;font-weight:600;color:var(--muted);}
.evr-badge{display:inline-flex;gap:6px;align-items:center;font-size:.76rem;font-weight:600;padding:3px 10px;
           border-radius:999px;background:var(--surface2);border:1px solid var(--line);}
.evr-badge i{width:8px;height:8px;border-radius:50%;display:block;background:var(--teal);}
.evr-badge.rules i{background:var(--warn);}
.evr-badge.warm i{background:var(--warm);}
.evr-badge.off i{background:var(--warn);}

.evr-steps{display:flex;gap:8px;margin:6px 0 18px;overflow-x:auto;}
.evr-step{flex:1 1 0;min-width:108px;background:var(--surface);border:1px solid var(--line);border-radius:12px;padding:8px 12px;}
.evr-step b{display:block;white-space:nowrap;font-family:'Space Grotesk';font-size:.92rem;}
.evr-step span{font-size:.74rem;color:var(--muted);}
.evr-step.on{border-color:var(--teal);background:var(--surface2);box-shadow:0 0 0 1px var(--teal) inset;}
.evr-step.on span{color:var(--teal);}
.evr-step.done b::after{content:" \\2713";color:var(--teal);}

.evr-chat{display:flex;flex-direction:column;gap:8px;}
.evr-msg{max-width:90%;padding:8px 12px;border-radius:14px;background:var(--surface2);border:1px solid var(--line);}
.evr-msg b{display:block;font-size:.72rem;color:var(--muted);font-weight:600;}
.evr-msg.flag{border-color:var(--danger);}
.evr-msg.rumour{border-color:var(--warn);}
.evr-kpis{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin-bottom:10px;}
.evr-kpi{background:var(--surface2);border-radius:12px;padding:10px 12px;}
.evr-kpi b{display:block;font-family:'Space Grotesk';font-size:1.6rem;line-height:1.1;}
.evr-kpi span{font-size:.75rem;color:var(--muted);}
.evr-gauge{height:10px;border-radius:6px;background:var(--idle);overflow:hidden;margin-bottom:8px;}
.evr-gauge div{height:100%;border-radius:6px;}
.evr-chip{display:inline-block;font-size:.74rem;font-weight:600;padding:2px 9px;border-radius:999px;
          border:1px solid var(--danger);color:var(--danger);margin:4px 6px 0 0;}
.evr-chip.t{border-color:var(--teal);color:var(--teal);}
.evr-ver{background:var(--surface);border:1px solid var(--line);border-radius:14px;padding:14px;height:100%;}
.evr-ver h4{font-size:.82rem;color:var(--muted);margin:0 0 6px 0;font-family:'Inter' !important;font-weight:600;}
.evr-limit{padding:10px 12px;border-radius:10px;background:var(--surface2);font-size:.88rem;margin-top:10px;}
.evr-limit b{color:var(--warm);}
.evr-sign{padding:10px 0;border-top:1px solid var(--line);}
.evr-sign:first-child{border-top:0;}
.evr-dot{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:8px;}
.evr-meter{display:inline-flex;gap:3px;margin-left:10px;vertical-align:middle;}
.evr-meter span{width:18px;height:6px;border-radius:3px;background:var(--idle);}
.evr-meter span.f{background:var(--warn);}
.evr-quote{color:var(--muted);font-size:.88rem;margin-left:18px;}
.evr-before{border:1px solid var(--danger);background:rgba(255,107,107,.07);border-radius:14px;padding:14px;height:100%;}
.evr-after{border:1px solid var(--warm);background:rgba(255,184,107,.09);border-radius:14px;padding:14px;height:100%;}
.evr-report{border:1px solid var(--teal);background:linear-gradient(180deg,rgba(46,196,182,.10),var(--surface));
            border-radius:14px;padding:18px;height:100%;}
.evr-big{font-family:'Space Grotesk';font-size:2.3rem;font-weight:700;line-height:1;}
.evr-hero{padding:26px 0 8px 0;}
.evr-hero h1{font-size:2.3rem;margin:0 0 6px 0;}
.evr-ph{font-size:.82rem;color:var(--muted);}
</style>
"""

LOGO = """<svg viewBox="0 0 32 32" aria-hidden="true"><circle cx="16" cy="16" r="3.2" fill="#2ec4b6"/>
<circle cx="16" cy="16" r="8" fill="none" stroke="#2ec4b6" stroke-width="2" opacity=".7"/>
<circle cx="16" cy="16" r="13" fill="none" stroke="#2ec4b6" stroke-width="2" opacity=".35"/></svg>"""


def inject():
    st.markdown(CSS, unsafe_allow_html=True)


def esc(text):
    return html.escape(str(text))


def brand():
    return f"<div class='evr-brand'>{LOGO}<div>Evrithon<div class='evr-sub'>See the impact. Trace the spread. Choose a better response.</div></div></div>"


def badge(text, kind=""):
    return f"<span class='evr-badge {kind}'><i></i>{esc(text)}</span>"


def source_badge_html(outcome):
    if outcome is None:
        return ""
    if outcome.source == "ai":
        return badge(f"AI analysis · Gemini ({outcome.model})")
    return badge("Offline rules, not AI", "off")


def stepper(labels, subs, current):
    parts = []
    for index, (label, sub) in enumerate(zip(labels, subs)):
        css = "on" if index == current else ("done" if index < current else "")
        parts.append(f"<div class='evr-step {css}'><b>{index + 1} {esc(label)}</b><span>{esc(sub)}</span></div>")
    return "<div class='evr-steps'>" + "".join(parts) + "</div>"


def chat(messages, flagged=(), rumour=()):
    rows = []
    for index, (speaker, text) in enumerate(messages):
        css = "flag" if index in flagged else ("rumour" if index in rumour else "")
        rows.append(f"<div class='evr-msg {css}'><b>{esc(speaker)}</b>{esc(text)}</div>")
    return "<div class='evr-chat'>" + "".join(rows) + "</div>"


def kpis(items):
    cells = "".join(f"<div class='evr-kpi'><b>{esc(v)}</b><span>{esc(label)}</span></div>" for v, label in items)
    return f"<div class='evr-kpis'>{cells}</div>"


def gauge(value):
    value = max(0, min(100, int(value)))
    colour = "#2ec4b6" if value < 30 else ("#ffd166" if value < 60 else "#ff6b6b")
    return f"<div class='evr-gauge'><div style='width:{value}%;background:{colour}'></div></div>"


def meter(level):
    level = {"low": 1, "medium": 2, "high": 3}.get(level, 1)
    return "<span class='evr-meter'>" + "".join(f"<span class='{'f' if i < level else ''}'></span>" for i in range(3)) + "</span>"
