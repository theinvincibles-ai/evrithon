"""
engines/empathy_repair.py - MODULE E: Empathy & Repair Studio.

Three tools:
  1. Rewrite: turn a hurtful message into a respectful one that still says what you mean.
  2. Perspective: questions that help you imagine how others might see a situation.
  3. Scenarios: short "what would you do?" stories with choices and outcomes.
"""

import json
import random
from pathlib import Path

from core import orchestrator
from core.schemas import PerspectiveResult, RewriteResult, Scenario
from safety.output_guard import find_problems
from services.local_fallback import offline_perspective, offline_rewrite

DATA = Path(__file__).resolve().parent.parent / "data"

REWRITE_TASK = """A student wants to send the message below but it may be hurtful.
Rewrite it so it is respectful and calm, but KEEP the legitimate point (for example: being upset,
disagreeing, asking for something to stop). Do not make it fake or over-sweet. Never add insults or revenge.
If the message has no legitimate point (e.g. it is only an insult), suggest a kind message or simply not sending it.
- rewrite: the new message (1-3 sentences, sounds like a real student).
- intent_kept: what the student was really trying to say.
- what_changed: 2-4 bullet points.
- why_it_helps: one sentence."""

PERSPECTIVE_TASK = """Help a student think about the situation below from other people's points of view.
- questions: 4-6 reflective questions (about the target, the sender, bystanders, and the future).
- possible_feelings: feelings different people MIGHT have (say 'might'; never claim to know).
- reminder: one sentence reminding the student that the targeted person is never responsible for stopping harm,
  and that talking to a trusted adult is a good option."""

SCENARIO_TASK = """Create a short, realistic, age-appropriate digital citizenship scenario for students aged 11-14
about the topic below. Use made-up names. No violence details, nothing sexual.
- title, situation (3-4 sentences, ends with a choice to make)
- choices: exactly 4, each with text, outcome (what could happen next, 1-2 sentences) and kindness
  (0 = makes things worse, 1 = neutral, 2 = helpful). Include at least one helpful choice and one harmful choice.
  Helpful choices must never require the targeted person to fix the problem alone.
- lesson: one sentence."""


def rewrite(message, provider):
    def ai(provider, clean):
        return provider.generate(REWRITE_TASK, [("Message", clean["Message"])], RewriteResult)
    outcome = orchestrator.run({"Message": message}, ai, lambda clean: offline_rewrite(clean["Message"]), provider, max_chars=1000)
    # Extra check: the rewrite itself must be clean (the output guard already removed unsafe sentences).
    if outcome.ok and find_problems(outcome.result.rewrite):
        outcome.result.rewrite = "Maybe don't send this one. Take a break and talk it through with someone you trust."
    return outcome


def perspective(situation, provider):
    def ai(provider, clean):
        return provider.generate(PERSPECTIVE_TASK, [("Situation", clean["Situation"])], PerspectiveResult)
    return orchestrator.run({"Situation": situation}, ai, lambda clean: offline_perspective(clean["Situation"]), provider)


def load_scenarios():
    """Scenarios written in advance (data/scenarios.json). Used for practice and in offline mode."""
    with open(DATA / "scenarios.json", encoding="utf-8") as file:
        return [Scenario.model_validate(item) for item in json.load(file)]


def generate_scenario(topic, provider, seed=None):
    def ai(provider, clean):
        return provider.generate(SCENARIO_TASK, [("Topic", clean["Topic"])], Scenario, temperature=0.7)

    def offline(clean):
        bank = load_scenarios()
        return random.Random(seed).choice(bank)
    return orchestrator.run({"Topic": topic}, ai, offline, provider, max_chars=300)
