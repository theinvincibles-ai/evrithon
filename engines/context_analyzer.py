"""
engines/context_analyzer.py - MODULE A: Context Intelligence.

Reads a message or a whole conversation and explains what MIGHT be going on:
evidence, facts vs. guesses, what's missing, and kind next steps.
Live mode asks Gemini. Offline mode uses simple word rules (services/local_fallback.py).

DEEP READING (live mode): Gemini reads the WHOLE chat as numbered messages, so it can say who said what to whom,
the tone of each message given what came before, whether things get worse over time, how serious each sign is,
and which messages the later stages should use. It is still ONE AI call. Plain code in core/ai_reading.py then
checks every number and name against the real chat before any stage trusts it.
"""

from core import orchestrator
from core.schemas import ContextAnalysis
from services.local_fallback import offline_context_analysis, split_messages

TASK = """Analyse the conversation below for a student learning about digital safety.
Possible categories (use the exact ids): harmless_or_supportive, potentially_hurtful, harassment_or_threat,
repeated_targeting, social_exclusion, unverified_rumour, manipulation, emotional_distress, unclear_context.
- Pick only categories with real evidence. Quote SHORT evidence from the text for each.
- Jokes, slang, sarcasm and normal disagreement between friends are NOT bullying by themselves.
- Use repeated_targeting ONLY if the text shows the same behaviour happening more than once.
- Separate observed_facts (what the text actually says) from assumptions_to_avoid.
- List missing_context: what we would need to know to be sure.
- overall_level must be one of: okay, unclear, concerning, serious.
- next_steps: 2-5 constructive, kind, practical steps (never revenge).
- trusted_adult_suggested: true if there is any safety risk, threat or serious distress.

Think about the WHOLE conversation, not single words:
- Who says what to whom? A word like "stupid" about a game is different from "stupid" aimed at a person.
  Friends teasing each other who both laugh is different from several people piling on one person.
- Read each message in the light of the messages before it (a "lol" after a cruel message can be joining in).
- Does it get worse, stay the same, or calm down over time? Did anyone push back or support the target?
- severity (none, mild, moderate, severe) is about THIS chat: who is targeted, how many join in, threats, spreading.
- When you are unsure, say so (low confidence, "unclear") instead of guessing. Do not flag a word just because it
  sounds rude; do not miss harm that uses polite or coded words.
Fill these boxes too (message numbers are the numbers in [brackets]; never put the [number] inside a quote):
- how_i_read_it: 3-6 short steps showing how you reasoned about the whole chat.
- escalation (calming, steady, rising, mixed, unclear) and escalation_note (one sentence, mention message numbers).
- people: main_sender, target, joined_in, supporters - names exactly as written in the chat, '' if nobody.
- message_readings: one entry for EVERY message: number, speaker, role (started_it, joined_in, targeted, supporter,
  bystander, neutral), tone (2-4 words), labels (category ids that fit that message, or pressure_to_share; [] if none),
  severity, note (one short sentence).
- key_message: the number of the one message a student should follow through the case (the rumour's first line, or the
  most harmful message). 0 if nothing is harmful.
- rumour_messages: if a rumour is retold, the original then each retelling in order; else [].
- repair_messages: up to 2 messages most worth rewriting kindly (hurtful, excluding or pressuring); else [].
- spread: forward_pull (low, medium, high: how tempting to forward), exaggeration (low, medium, high: how likely to be
  exaggerated when retold), reason (one sentence)."""


def numbered(conversation):
    """The chat as numbered lines, e.g. '[1] Neil: hi'. Numbers match split_messages(), which every stage uses."""
    return "\n".join(f"[{i}] {speaker}: {text}" for i, (speaker, text) in enumerate(split_messages(conversation), start=1))


def ai_analysis(provider, texts):
    parts = [("Conversation (numbered messages)", numbered(texts["Conversation"]))]
    if texts.get("Context"):
        parts.append(("Optional background context", texts["Context"]))
    return provider.generate(TASK, parts, ContextAnalysis)


def offline_analysis(texts):
    return offline_context_analysis(texts["Conversation"], texts.get("Context", ""))


def analyse(conversation, context, provider):
    texts = {"Conversation": conversation}
    if context and context.strip():
        texts["Context"] = context
    return orchestrator.run(texts, ai_analysis, offline_analysis, provider)
