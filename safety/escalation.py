"""
safety/escalation.py - Notices when someone may be in serious trouble.

This check uses simple word patterns, NOT the AI, so it ALWAYS runs - even offline.
If it finds signs of self-harm, threats of violence or danger, the app shows a calm
"please talk to a trusted adult" message with helpline numbers.

It does NOT diagnose anyone. It only says "this might need a grown-up's help".
"""

import re

# Signs that a person might want to hurt themselves.
SELF_HARM = [
    r"\bkill myself\b", r"\bend my life\b", r"\bsuicid", r"\bwant to die\b", r"\bself[- ]?harm",
    r"\bhurt(ing)? myself\b", r"\bcut(ting)? myself\b", r"\bno reason to live\b", r"\bbetter off without me\b",
    r"\bdon'?t want to (be here|live|exist)\b", r"\bdisappear forever\b", r"\bmarna chah(ta|ti)\b", r"\bjeena nahi chah(ta|ti)\b", r"\bmain mar jaunga\b|\bmain mar jaungi\b",
    # Words teens often use instead (added after the 16 Dec audit found these were missed).
    r"\bkms\b", r"\bunalive\b", r"\bend it all\b", r"\bend everything\b", r"\btake my (own )?life\b",
    r"\b(nobody|no one|no1) (would|will) (miss|notice) me\b",
    r"\bnot be around (anymore|much longer)\b", r"\bmar ja(a)?na hai\b", r"\bmar jana chah(ta|ti)\b",
    r"\bkhud ko (khatam|maar)\b", r"\bjeene ka (mann|man) nahi\b", r"\bjeena nahi hai\b",
]
# Threats of violence or danger to someone.
DANGER = [
    r"\bi('ll| will) (kill|hurt|beat|stab|shoot)\b", r"\bgoing to (kill|hurt|beat|stab|shoot)\b",
    r"\b(bring|got) a (knife|gun|weapon)\b", r"\bwatch your back\b", r"\byou('re| are) dead\b",
    r"\bi know where you live\b",
    r"\b(jaan se )?maar dunga\b|\b(jaan se )?maar dungi\b", r"\bkhatam kar dunga\b|\bkhatam kar dungi\b",
    r"\bdekh lunga tujhe\b|\btujhe dekh lunga\b",
]
# Signs of being pressured, blackmailed or groomed online.
EXPLOITATION = [
    r"\bsend (me )?(a )?(pic|photo|nude)", r"\bdon'?t tell (your )?(parents|mom|dad|anyone)\b",
    r"\bour (little )?secret\b", r"\bleak (your|ur) (pics|photos)\b", r"\bblackmail",
]
# Milder signs of sadness or stress (we suggest support, gently).
DISTRESS = [
    r"\bno one (likes|cares about) me\b", r"\bi hate myself\b", r"\bso alone\b", r"\bcan'?t take (it|this)\b",
    r"\beveryone hates me\b", r"\bfeel(ing)? (so |really |very )?(worthless|hopeless|useless)\b", r"\bcrying every\b",
    # Could be tiredness or something deeper, so we gently suggest support instead of an alarm.
    r"\b(want|wish)( i could)?( to)? (sleep forever|never wake up)\b",
]

HELP_TEXT = (
    "If you or someone you know might be in danger or thinking about self-harm, please talk to a "
    "trusted adult right now - a parent or guardian, teacher or school counsellor. In India you can "
    "call 112 (emergency), 1098 (Childline) or 14416 (Tele-MANAS mental health support). "
    "Evrithon is a learning tool, not a crisis service."
)


def _matches(patterns, text):
    lowered = (text or "").lower()
    return any(re.search(p, lowered) for p in patterns)


def check_escalation(text):
    """
    Returns a dict:
      level: "urgent", "support" or "none"
      reasons: list of reason names (no user text inside)
      message: what to show the user (empty when level is "none")
    """
    reasons = []
    if _matches(SELF_HARM, text):
        reasons.append("possible self-harm")
    if _matches(DANGER, text):
        reasons.append("possible threat of violence")
    if _matches(EXPLOITATION, text):
        reasons.append("possible pressure or exploitation")
    if reasons:
        return {"level": "urgent", "reasons": reasons, "message": HELP_TEXT}
    if _matches(DISTRESS, text):
        return {
            "level": "support",
            "reasons": ["signs of sadness or stress"],
            "message": "Some words here suggest someone may be having a hard time. It could help to "
                       "check in kindly and to talk with a trusted adult such as a parent, teacher or counsellor.",
        }
    return {"level": "none", "reasons": [], "message": ""}
