"""
engines/classmate_sim.py - Pretend classmates who answer in the practice chat.

SAFETY RULES (also written in the AI task below):
  - Only people who are ALREADY in the chat can "speak" (never the student, never a new name).
  - Replies are kind, neutral or supportive. They never insult, threaten, take revenge or pile on.
  - Every reply passes the same safety filter as everything else, and is dropped if it still has a problem.
  - If danger words were typed, no pretend replies are made at all (the help message is shown instead).
  - The screen always labels these messages "AI-simulated" (or "Offline practice reply").
"""

import re

from core import orchestrator
from core.schemas import ClassmateReplies, SimReply
from safety.privacy import generate_without_names
from safety.output_guard import find_problems
from services.local_fallback import NEGATIVE, RULES

MAX_REPLIES = 2
MAX_REPLY_CHARS = 200

SIM_TASK = """You are helping a practice chat for students aged 11-14 about digital kindness.
The student just sent the LAST message. Write 1 or 2 short replies from OTHER people in the chat.
Rules:
- Each reply's speaker must be exactly one of the names in "Allowed speakers". Never write as the student who sent the last message.
- Sound like a real student: short, casual, no slang that is rude.
- Replies must be kind, neutral or supportive. NEVER insult, threaten, mock, take revenge, pile on, or spread rumours.
- If the last message is hurtful, the replies should show a realistic, calm reaction: someone is hurt, someone says
  that wasn't ok, or someone checks in with the person who was targeted. Nobody should escalate.
- No phone numbers, addresses, links or personal information. No romance or anything sexual.
- replies: a list of {speaker, text}, 1 or 2 items, text under 200 characters."""


def _hurtful(text):
    patterns = [p for category in NEGATIVE + ["unverified_rumour"] for p in RULES[category]]
    return any(re.search(p, text, re.IGNORECASE) for p in patterns)


def offline_replies(clean):
    """Fixed practice replies (no AI). Which one is used depends only on whether the last message looks hurtful."""
    names = [n.strip() for n in clean["Allowed speakers"].split(",") if n.strip()]
    last = clean["Conversation"].strip().splitlines()[-1] if clean["Conversation"].strip() else ""
    if not names:
        return ClassmateReplies(replies=[])
    if _hurtful(last):
        lines = ["hey, that wasn't ok", "are you alright? that sounded harsh"]
    else:
        lines = ["got it", "sounds good to me"]
    return ClassmateReplies(replies=[SimReply(speaker=names[i % len(names)], text=t) for i, t in enumerate(lines)])


def tidy(result, allowed):
    """Keep only safe replies from allowed speakers, short, at most MAX_REPLIES."""
    kept = []
    for reply in result.replies:
        text = " ".join(reply.text.split())[:MAX_REPLY_CHARS]
        if reply.speaker in allowed and text and not find_problems(text):
            kept.append(SimReply(speaker=reply.speaker, text=text))
    return kept[:MAX_REPLIES]


def simulate_replies(conversation, allowed, provider):
    """Returns (list of SimReply, outcome). `allowed` = names who may answer (not the student)."""
    allowed = [a for a in allowed if a and a != "(unknown)"]
    if not allowed:
        return [], None

    def ai(provider, clean):
        return generate_without_names(provider, SIM_TASK, [("Conversation", clean["Conversation"]),
                                            ("Allowed speakers", clean["Allowed speakers"])], ClassmateReplies)

    outcome = orchestrator.run({"Conversation": conversation, "Allowed speakers": ", ".join(allowed)},
                               ai, offline_replies, provider)
    if not outcome.ok or outcome.escalation.get("level") != "none":
        return [], outcome
    return tidy(outcome.result, allowed), outcome
