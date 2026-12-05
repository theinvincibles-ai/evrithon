"""
engines/coach.py - Plain-language AI "coach" pieces used by the New UI.

Four small jobs, each with the same safe pattern as the other engines (input guard, danger-word check,
AI answer that must fit a form, safety filter, and a labelled offline fallback):
  1. coach_message:      how ONE typed message might land, plus a kinder version
  2. explain_simulation: what the Ripple numbers mean, in simple words
  3. review_replies:     which replies in a chat help and which hurt
  4. case_summary:       a short summary and next steps for the whole case
The AI never sets the numbers. Code does the maths; the AI only explains it.
"""

import re

from core import orchestrator
from core.schemas import (CATEGORIES, CaseSummary, MessageCoaching, ReplyItem, ReplyReview, SimulationExplanation)
from services.local_fallback import RULES, offline_context_analysis, offline_rewrite

COACH_TASK = """A student is practising a chat and just typed the LAST message ("Message" below). The earlier chat is only context.
Help the student think before sending. Judge ONLY the typed message.
- categories: only those with real evidence IN THE TYPED MESSAGE (use these exact ids: potentially_hurtful, harassment_or_threat,
  social_exclusion, unverified_rumour, manipulation, emotional_distress, harmless_or_supportive). Quote SHORT evidence from the message.
  Empty list if nothing stands out. Jokes between friends are not harm by themselves.
- how_it_might_land: 2-3 short sentences about how the OTHER person (and the group) might feel or react. Use 'might' or 'could'.
- risk_level: okay, unclear, concerning or serious.
- kinder_version: only if the message could hurt; a calmer message that keeps the legitimate point. If the message is fine, leave it empty.
- why_it_helps: one sentence about why the kinder version is better (empty if no kinder version).
- uncertainty: what you cannot know from text alone."""

SIM_EXPLAIN_TASK = """Explain a pretend-class simulation to a student aged 11-14 in simple words. The numbers were made by fixed rules;
you must only explain them and never change or invent numbers.
- what_happened: 2-3 sentences using the real names and numbers in the facts.
- what_made_the_difference: one or two sentences comparing the student's choice with the other choices.
- what_to_try: 2-3 kind, practical actions. Never suggest revenge or public shaming.
Remind them this is a hypothetical simulation, not a prediction about real people."""

REPLY_TASK = """Below is a chat in which someone seems upset or in need of support. Look at each reply written AFTER their first
upset message. For each reply, say whether it HELPS, HURTS or is UNCLEAR for the person who reached out, and why in one short sentence.
- items: one item per reply (speaker, text copied exactly from the chat, effect = helps / hurts / unclear, why).
- summary: two sentences on how the replies might shape what happens next. Never judge anyone's character; talk about the replies."""

SUMMARY_TASK = """Write a short case summary for a student aged 11-14 from the facts below. Use only the facts given.
- summary: 3 sentences.
- what_helped_or_hurt: 2-4 bullet points about choices that could help or hurt.
- next_steps: 3-4 kind, practical steps. The targeted person is never responsible for fixing it alone; include a trusted adult."""


def _real(findings):
    return [f for f in findings if f.category in CATEGORIES and f.category not in ("harmless_or_supportive", "unclear_context")]


# ---------------------------------------------------------------- 1. one typed message

def coach_message(chat_before, message, llm):
    def ai(provider, clean):
        return provider.generate(COACH_TASK, [("Earlier chat", clean["Earlier chat"]), ("Message", clean["Message"])], MessageCoaching)

    def offline(clean):
        analysis = offline_context_analysis(clean["Message"], "")
        found = _real(analysis.categories)
        landing = [f"It could come across as: {CATEGORIES[f.category].lower()}." for f in found] or \
                  ["The word-pattern check found nothing hurtful, but it cannot judge tone, so re-read it as the other person."]
        rewritten = offline_rewrite(clean["Message"]) if found else None
        return MessageCoaching(
            categories=analysis.categories, how_it_might_land=landing,
            risk_level="concerning" if found else "unclear",
            kinder_version=rewritten.rewrite if rewritten else "",
            why_it_helps=rewritten.why_it_helps if rewritten else "",
            uncertainty="Offline rules only match words. They cannot understand sarcasm, slang or friendship.")

    return orchestrator.run({"Earlier chat": chat_before or "(no earlier messages)", "Message": message}, ai, offline, llm, max_chars=1500)


# ---------------------------------------------------------------- 2. what the simulation means

def explain_simulation(facts, llm):
    def ai(provider, clean):
        return provider.generate(SIM_EXPLAIN_TASK, [("Facts", clean["Facts"])], SimulationExplanation)

    def offline(clean):
        return SimulationExplanation(
            what_happened=clean["Facts"].split("\n")[0],
            what_made_the_difference="Compare the choice cards: the same pretend people act each time, so only your choice changes the result.",
            what_to_try=["Pause before forwarding anything.", "Ask where it came from, or ask for a source.",
                         "Support the person it is about, and tell a trusted adult."])

    return orchestrator.run({"Facts": facts}, ai, offline, llm, max_chars=2500)


# ---------------------------------------------------------------- 3. which replies help

def review_replies(conversation, llm):
    def ai(provider, clean):
        return provider.generate(REPLY_TASK, [("Chat", clean["Chat"])], ReplyReview)

    def offline(clean):
        items, started = [], False
        for line in clean["Chat"].splitlines():
            speaker, _, text = line.partition(":")
            text = text.strip()
            if not text:
                continue
            if any(re.search(p, text, re.IGNORECASE) for p in RULES["emotional_distress"]):
                started = True
                continue
            if not started:
                continue
            supportive = any(re.search(p, text, re.IGNORECASE) for p in RULES["harmless_or_supportive"][:1] + [r"\bi care\b", r"\bhere for you\b", r"\bare you (ok|okay|alright)\b", r"\bwant to talk\b"])
            dismissive = re.search(r"\b(lol|lmao|drama|dramatic|overreact\w*|attention|whatever)\b", text, re.IGNORECASE)
            effect = "helps" if supportive else ("hurts" if dismissive else "unclear")
            items.append(ReplyItem(speaker=speaker.strip(), text=text, effect=effect,
                                   why="Matches a word pattern. Offline rules cannot judge tone." if effect != "unclear" else ""))
        return ReplyReview(items=items, summary="Replies that show care can help someone feel less alone; laughing it off can hurt.")

    return orchestrator.run({"Chat": conversation}, ai, offline, llm)


# ---------------------------------------------------------------- 4. case summary

def case_summary(facts, llm):
    def ai(provider, clean):
        return provider.generate(SUMMARY_TASK, [("Facts", clean["Facts"])], CaseSummary)

    def offline(clean):
        return CaseSummary(summary=clean["Facts"].split("\n")[0],
                           what_helped_or_hurt=["Forwarding spreads a message further; verifying and supporting slows it down."],
                           next_steps=["Pause before replying or forwarding.", "Check in privately with the person it is about.",
                                       "Tell a trusted adult. The targeted person never has to fix this alone."])

    return orchestrator.run({"Facts": facts}, ai, offline, llm, max_chars=3000)
