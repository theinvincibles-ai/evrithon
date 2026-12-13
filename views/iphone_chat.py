"""
views/iphone_chat.py - The signature Evrithon visual: a realistic iPhone showing a Messages conversation.

HOW IT WORKS (simple version)
  - render_iphone_chat(model, ...) takes the chat "view-model" from core/message_model.py and
    returns a string of HTML. It does NOT know about any particular scenario: it draws whatever messages it is given.
  - show_iphone_chat(...) displays that HTML with st.html().
  - Every piece of text that came from the user is passed through html.escape() first,
    so a message like "<script>alert(1)</script>" is shown as plain text and can never run.
  - The CSS is all scoped with the prefix "evp-" so it cannot disturb the rest of the app.

HONESTY
  - The phone frame, status bar and (usually) the times are ILLUSTRATIVE. A caption under the phone says so.
    The MESSAGES are exactly what was entered.
  - "Analysis mode" shows small labelled chips (symbol + words) on the messages Evrithon's analysis points at.
    With analysis mode OFF the phone looks like a normal Messages conversation: no flags at all.
"""

import html

import streamlit as st

CSS = """
<style>
.evp-wrap{display:flex;flex-direction:column;align-items:center;gap:10px;width:100%}
.evp-device{position:relative;width:min(344px,100%);aspect-ratio:344/700;border-radius:54px;padding:11px;
  background:linear-gradient(150deg,#4a4d55 0%,#1b1c20 38%,#31343b 100%);
  box-shadow:0 0 0 2px #0b0c0f,inset 0 0 0 2px #5d616a,0 28px 60px rgba(0,0,0,.55),0 6px 18px rgba(0,0,0,.4);}
.evp-btn{position:absolute;width:3px;border-radius:2px;background:#3b3e45}
.evp-btn.a{left:-3px;top:112px;height:30px}.evp-btn.b{left:-3px;top:160px;height:54px}
.evp-btn.c{left:-3px;top:224px;height:54px}.evp-btn.p{right:-3px;top:178px;height:84px}
.evp-screen{position:relative;width:100%;height:100%;border-radius:43px;background:#fff;overflow:hidden;
  display:flex;flex-direction:column;color:#000;
  font-family:-apple-system,BlinkMacSystemFont,"SF Pro Text","Inter",system-ui,sans-serif;text-align:left}
.evp-island{position:absolute;top:11px;left:50%;transform:translateX(-50%);width:96px;height:28px;border-radius:20px;background:#000;z-index:4}
.evp-status{flex-shrink:0;height:50px;display:flex;justify-content:space-between;align-items:flex-end;padding:0 28px 5px 34px;
  font-size:15px;font-weight:600;letter-spacing:-.2px;background:#f7f7f9}
.evp-status svg{height:12px;width:auto;margin-left:5px;vertical-align:middle}
.evp-nav{flex-shrink:0;background:#f7f7f9;border-bottom:1px solid #dcdce1;padding:2px 10px 8px;
  display:grid;grid-template-columns:48px 1fr 48px;align-items:start}
.evp-back{color:#0b84fe;display:flex;align-items:center;height:30px}
.evp-back svg{height:20px;width:auto}
.evp-id{display:flex;flex-direction:column;align-items:center;gap:2px;min-width:0}
.evp-stack{display:flex;height:34px}
.evp-av{width:30px;height:30px;border-radius:50%;display:flex;align-items:center;justify-content:center;color:#fff;
  font-size:12px;font-weight:600;border:2px solid #f7f7f9;flex-shrink:0}
.evp-stack .evp-av+.evp-av{margin-left:-9px}
.evp-title{font-size:11.5px;color:#1c1c1e;max-width:100%;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.evp-title b{font-weight:600}.evp-title span{color:#8e8e93}
.evp-scroll{flex:1;min-height:0;overflow-y:auto;display:flex;flex-direction:column-reverse;overscroll-behavior:contain}
.evp-thread{display:flex;flex-direction:column;padding:8px 10px 4px}
.evp-date{align-self:center;font-size:11px;color:#8e8e93;margin:6px 0 8px;text-align:center}
.evp-sender{font-size:11px;color:#6e6e73;margin:7px 0 1px 38px}
.evp-row{display:flex;align-items:flex-end;gap:6px;margin-top:2px}
.evp-row.first{margin-top:7px}
.evp-row.in{justify-content:flex-start}.evp-row.out{justify-content:flex-end}
.evp-slot{width:26px;height:26px;flex-shrink:0}
.evp-slot .evp-av{width:26px;height:26px;font-size:10px;border:0}
.evp-col{display:flex;flex-direction:column;max-width:76%;min-width:0}
.evp-row.out .evp-col{align-items:flex-end}
.evp-bubble{padding:7px 12px;border-radius:18px;font-size:15px;line-height:1.3;overflow-wrap:anywhere;word-break:break-word;
  background:#e9e9eb;color:#000;position:relative}
.evp-row.out .evp-bubble{background:#0b84fe;color:#fff}
.evp-row.in:not(.last) .evp-bubble{border-bottom-left-radius:6px}.evp-row.in:not(.first) .evp-bubble{border-top-left-radius:6px}
.evp-row.out:not(.last) .evp-bubble{border-bottom-right-radius:6px}.evp-row.out:not(.first) .evp-bubble{border-top-right-radius:6px}
.evp-row.in.last .evp-bubble{border-bottom-left-radius:5px}.evp-row.out.last .evp-bubble{border-bottom-right-radius:5px}
.evp-sim{font-size:10px;font-weight:600;color:#6e6e73;margin:2px 4px 0;letter-spacing:.02em}
.evp-time{font-size:10.5px;color:#8e8e93;margin:2px 4px 0}
.evp-sr{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
.evp-flag-risk .evp-bubble{outline:2px solid #e03131;outline-offset:2px}
.evp-flag-uncertain .evp-bubble{outline:2px solid #e8a100;outline-offset:2px}
.evp-flag-support .evp-bubble{outline:2px solid #12a37f;outline-offset:2px}
.evp-selected .evp-bubble{box-shadow:0 0 0 5px rgba(11,132,254,.28)}
.evp-chips{display:flex;flex-wrap:wrap;gap:4px;margin-top:5px}
.evp-chip{display:inline-flex;align-items:center;gap:4px;font-size:10.5px;font-weight:600;line-height:1;padding:4px 7px;border-radius:999px;border:1px solid}
.evp-chip i{font-style:normal;font-size:10px}
.evp-chip.risk{background:#ffe9e9;color:#9c1c1c;border-color:#e03131}
.evp-chip.uncertain{background:#fff3cf;color:#7a5200;border-color:#e8a100}
.evp-chip.support{background:#d9f6ec;color:#07664c;border-color:#12a37f}
.evp-chip.rules{border-style:dashed}
.evp-composer{flex-shrink:0;display:flex;gap:8px;align-items:center;padding:7px 10px 24px;background:#fff;border-top:1px solid #ececf0}
.evp-input{flex:1;border:1px solid #cfcfd4;border-radius:18px;padding:6px 12px;font-size:14px;color:#a0a0a6}
.evp-send{width:28px;height:28px;border-radius:50%;background:#0b84fe;display:flex;align-items:center;justify-content:center}
.evp-send svg{width:14px;height:14px}
.evp-home{position:absolute;bottom:7px;left:50%;transform:translateX(-50%);width:118px;height:4px;border-radius:3px;background:#111}
.evp-caption{font-size:12px;line-height:1.4;color:#8fa7bd;text-align:center;max-width:344px}
</style>
"""

SIGNAL = '<svg viewBox="0 0 18 12" aria-hidden="true"><rect x="0" y="8" width="3" height="4" rx="1" fill="#000"/><rect x="5" y="5" width="3" height="7" rx="1" fill="#000"/><rect x="10" y="2.5" width="3" height="9.5" rx="1" fill="#000"/><rect x="15" y="0" width="3" height="12" rx="1" fill="#000"/></svg>'
WIFI = '<svg viewBox="0 0 17 12" aria-hidden="true"><path d="M8.5 11.2l2-2.2a2.9 2.9 0 0 0-4 0l2 2.2zM3.6 6.4l1.4 1.5a5.1 5.1 0 0 1 7 0l1.4-1.5a7.2 7.2 0 0 0-9.8 0zM.6 3.2L2 4.7a9.4 9.4 0 0 1 13 0l1.4-1.5a11.6 11.6 0 0 0-15.8 0z" fill="#000"/></svg>'
BATTERY = '<svg viewBox="0 0 27 12" aria-hidden="true"><rect x=".5" y=".5" width="22" height="11" rx="3.2" fill="none" stroke="#000" opacity=".4"/><rect x="2" y="2" width="19" height="8" rx="2" fill="#000"/><rect x="24" y="4" width="2" height="4" rx="1" fill="#000" opacity=".5"/></svg>'
BACK = '<svg viewBox="0 0 12 20" aria-hidden="true"><path d="M10 2L2 10l8 8" fill="none" stroke="#0b84fe" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/></svg>'
SEND = '<svg viewBox="0 0 14 14" aria-hidden="true"><path d="M7 12V3M3 6.5L7 2.5l4 4" fill="none" stroke="#fff" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>'

E = html.escape


def _avatar(name, colour, initials):
    return f'<div class="evp-av" style="background:{E(colour)}" title="{E(name)}">{E(initials)}</div>'


def _flag_class(annotations):
    """The outline colour class for a message in analysis mode (the strongest kind wins)."""
    kinds = {a["kind"] for a in annotations}
    for kind in ("risk", "uncertain", "support"):
        if kind in kinds:
            return f"evp-flag-{kind}"
    return ""


def _chips(annotations):
    parts = []
    for a in annotations:
        source = {"rules": "rule check", "ai_reading": "AI read it in context"}.get(a["source"], "from the analysis")
        rules = " rules" if a["source"] == "rules" else ""
        parts.append(f'<span class="evp-chip {E(a["kind"])}{rules}" title="{E(a["label"])} ({source})">'
                     f'<i aria-hidden="true">{E(a["symbol"])}</i>{E(a["label"])}'
                     f'<span class="evp-sr"> ({source})</span></span>')
    return '<div class="evp-chips">' + "".join(parts) + "</div>"


def caption_text(model):
    if not model["messages"]:
        return ""
    if model["times_illustrative"]:
        return ("Display only: the phone frame, status bar and times are illustrative, not recorded times. "
                "The messages are exactly what was entered.")
    return "Display only: the phone frame is illustrative. Times and messages are from the conversation."


def render_iphone_chat(model, analysis_mode=False, show_caption=True):
    """Return the HTML (a string) for the phone. `model` comes from core.message_model.build_chat_model()."""
    messages = model["messages"]
    people = model["participants"]
    stack = "".join(_avatar(p["name"], p["colour"], p["initials"]) for p in people[:3]) or _avatar("?", "#8e8e93", "?")
    count = f'<span> · {len(people)} people</span>' if model["is_group"] else ""

    rows = []
    if messages:
        rows.append(f'<div class="evp-date"><b>Today</b> {E(messages[0]["time_label"])}</div>')
    colours = {p["name"]: (p["colour"], p["initials"]) for p in people}
    for m in messages:
        if m["show_sender"]:
            rows.append(f'<div class="evp-sender">{E(m["speaker"])}</div>')
        flags = _flag_class(m["annotations"]) if analysis_mode else ""
        classes = ["evp-row", "out" if m["outgoing"] else "in", "first" if m["first_in_run"] else "",
                   "last" if m["last_in_run"] else "", flags, "evp-selected" if m["selected"] else ""]
        slot = ""
        if model["is_group"] and not m["outgoing"]:
            colour, init = colours.get(m["speaker"], ("#8e8e93", "?"))
            slot = '<div class="evp-slot">' + (_avatar(m["speaker"], colour, init) if m["show_avatar"] else "") + "</div>"
        spoken = f'{E(m["speaker"])} said' + (f" ({E(m['simulated'])}):" if m.get("simulated") else ":")
        note = ""
        if analysis_mode and m["annotations"]:
            note = _chips(m["annotations"])
        sim = f'<div class="evp-sim">✦ {E(m["simulated"])}</div>' if m.get("simulated") else ""
        time = f'<div class="evp-time">{E(m["time_label"])}</div>' if m["last_in_run"] else ""
        current = ' aria-current="true"' if m["selected"] else ""
        rows.append(
            f'<div class="{" ".join(c for c in classes if c)}" data-index="{m["index"]}"{current}>{slot}'
            f'<div class="evp-col"><div class="evp-bubble"><span class="evp-sr">{spoken} </span>{E(m["text"])}</div>'
            f'{sim}{note}{time}</div></div>')

    if not messages:
        rows.append('<div class="evp-date">No messages yet</div>')

    html_out = f"""
<div class="evp-wrap">
  <div class="evp-device">
    <span class="evp-btn a"></span><span class="evp-btn b"></span><span class="evp-btn c"></span><span class="evp-btn p"></span>
    <div class="evp-screen">
      <div class="evp-island"></div>
      <div class="evp-status" aria-hidden="true"><span>9:41</span><span>{SIGNAL}{WIFI}{BATTERY}</span></div>
      <div class="evp-nav">
        <div class="evp-back" aria-hidden="true">{BACK}</div>
        <div class="evp-id"><div class="evp-stack" aria-hidden="true">{stack}</div>
          <div class="evp-title"><b>{E(model["group_name"])}</b>{count}</div></div>
        <div></div>
      </div>
      <div class="evp-scroll" tabindex="0" role="log" aria-label="Conversation: {E(model["group_name"])}">
        <div class="evp-thread">{"".join(rows)}</div>
      </div>
      <div class="evp-composer" aria-hidden="true"><div class="evp-input">iMessage</div><div class="evp-send">{SEND}</div></div>
      <div class="evp-home"></div>
    </div>
  </div>
  {f'<div class="evp-caption">{E(caption_text(model))}</div>' if show_caption else ""}
</div>"""
    return CSS + html_out


def show_iphone_chat(model, analysis_mode=False, show_caption=True):
    """Draw the phone in the Streamlit page."""
    st.html(render_iphone_chat(model, analysis_mode, show_caption))
