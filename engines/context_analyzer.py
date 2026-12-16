"""
engines/context_analyzer.py - MODULE A: Context Intelligence.

Reads a message or a whole conversation and explains what MIGHT be going on:
evidence, facts vs. guesses, what's missing, and kind next steps.
Live mode asks Gemini. Offline mode uses simple word rules (services/local_fallback.py).
"""

from core import orchestrator
from core.schemas import ContextAnalysis
from safety.privacy import generate_without_names
from services.local_fallback import offline_context_analysis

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
- trusted_adult_suggested: true if there is any safety risk, threat or serious distress."""


def ai_analysis(provider, texts):
    # Privacy: Gemini sees "Person A", "Person B" instead of the senders' names; the names are put back after.
    parts = [("Conversation", texts["Conversation"])]
    if texts.get("Context"):
        parts.append(("Optional background context", texts["Context"]))
    return generate_without_names(provider, TASK, parts, ContextAnalysis)


def offline_analysis(texts):
    return offline_context_analysis(texts["Conversation"], texts.get("Context", ""))


def analyse(conversation, context, provider):
    texts = {"Conversation": conversation}
    if context and context.strip():
        texts["Context"] = context
    return orchestrator.run(texts, ai_analysis, offline_analysis, provider)
