"""views_new/widgets.py - Small shared pieces for the New UI. Everything typed by a user is escaped here."""

import html

import streamlit as st

E = html.escape


def paper(title, body_html):
    """A light 'paper' card. body_html must already be escaped."""
    st.html(f"<div class='evn-paper' role='region' aria-label='{E(title)}'><section><h4>{E(title)}</h4>{body_html}</section></div>")


def items(values):
    """A bullet list from plain strings (escaped)."""
    values = [v for v in values if v]
    return "<ul>" + "".join(f"<li>{E(str(v))}</li>" for v in values) + "</ul>" if values else "<p class='evn-none'>Nothing to show.</p>"


BAR_PARTS = [("saw_it", "#ff6b6b", "People who saw it"), ("changed_version", "#ffd166", "Changed version"),
             ("target_alone", "#ffb86b", "Target saw it, no support"), ("nobody_reported", "#a78bfa", "Nobody reported or told an adult")]


def coach_panel(outcome, metrics, try_next, on_try, button_key, show=lambda text: text):
    """
    The Ripple "AI coach" card. outcome: the explain_simulation Outcome (AI or offline).
    The score bar and the "Try next" choice come from the fixed rules, so they show the same with or without AI.
    show(): turns role words into names for display only (names are never sent to the AI).
    """
    if not outcome or not outcome.ok:
        return
    e, ai = outcome.result, outcome.source == "ai"
    why = e.why_it_spread or [e.what_happened]
    title = "🧑‍🏫 AI coach: why did it spread?" if ai else "📏 Why did it spread? (offline explanation)"
    label = (f"AI · Gemini ({outcome.model}) · checked by safety filter" if ai else "Offline · fixed text, no AI")
    parts = metrics.get("risk_parts", {})
    total = sum(parts.values()) or 1
    bar = "".join(f"<div style='width:{100 * parts.get(k, 0) / total:.1f}%;background:{c}'>{parts.get(k, 0) or ''}</div>"
                  for k, c, _ in BAR_PARTS if parts.get(k))
    key = "".join(f"<span><i style='background:{c}'></i>{E(name)}: {parts.get(k, 0)}</span>" for k, c, name in BAR_PARTS)
    html_ = (f"<div class='evn-coach {'' if ai else 'off'}' role='region' aria-label='Why did it spread'>"
             f"<h3>{E(title)}</h3><span class='evr-badge {'' if ai else 'off'}'><i></i>{E(label)}</span>"
             + items([show(w) for w in why])
             + f"<h4>Where your {metrics['unresolved_risk']} points came from</h4>"
             + (f"<div class='evn-bar' aria-hidden='true'>{bar}</div>" if bar else "<p>No risk points: nothing added to the score.</p>")
             + f"<div class='evn-bar-key'>{key}</div>")
    if try_next:
        tm = try_next["metrics"]
        html_ += (f"<div class='evn-next'><b>Try next:</b> {E(try_next['label'])}<br>"
                  f"<span>Same pretend class, same people. The rules say: <b>{tm['people_who_saw_it']} people</b> see it, "
                  f"risk <b>{tm['unresolved_risk']}</b>.</span>"
                  + (f"<br><span>{E(show(e.what_made_the_difference))}</span>" if ai and e.what_made_the_difference else "") + "</div>")
    else:
        html_ += "<div class='evn-next'><b>Nice:</b> no other mix of choices gives a lower risk for this pretend class.</div>"
    html_ += ("<div class='foot'>The AI only explains. It never changes the numbers: the score bar and \"Try next\" come from the "
              "fixed rules. Pretend class, not a prediction about real people.</div></div>")
    st.html(html_)
    if not ai and getattr(outcome, "ai_error", ""):
        st.caption("AI not used here: " + outcome.ai_error)
    if try_next:
        st.button("▶ Try this choice", key=button_key, type="primary", on_click=on_try, args=(try_next["action"], try_next["extras"]))
