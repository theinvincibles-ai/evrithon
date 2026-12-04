"""
core/case.py - The "glue" that turns five separate tools into ONE story (a Case).

A Case starts with a chat. Each step uses what the step before found:
  1. Understand  -> the signals found (exclusion, rumour, hurtful words...)
  2. Trace       -> the Ripple Simulator is SET UP from those signals
  3. Evolve      -> the rumour messages in the chat become the versions to compare
  4. Question    -> the two sides of the chat become the two accounts for the AI Mirror
  5. Repair      -> the hurtful messages in the chat are the ones we rewrite kindly
  Report         -> everything is collected on one card

IMPORTANT: every function here is plain Python (no AI). The AI only runs inside the engines.
That means the hand-offs are predictable, and we can test them.
"""

import re

from engines.empathy_repair import load_scenarios
from engines.ripple_simulator import RippleSettings, simulate
from services.local_fallback import NEGATIVE, RULES, split_messages

# Signals that mean "something worth looking at" (the two "calm" ones are left out)
REAL_SIGNALS = ["harassment_or_threat", "potentially_hurtful", "repeated_targeting", "social_exclusion",
                "unverified_rumour", "manipulation", "emotional_distress"]

# Which practice story fits which signal (titles come from data/scenarios.json)
SCENARIO_FOR_SIGNAL = [
    ("emotional_distress", "The Quiet Classmate"),
    ("manipulation", "The Secret Friend"),
    ("unverified_rumour", "Breaking News?"),
    ("social_exclusion", "The New Group"),
    ("harassment_or_threat", "The Heated Comment"),
    ("potentially_hurtful", "The Edited Photo"),
]

COMMON_WORDS = {"The", "This", "That", "And", "But", "Why", "What", "Who", "How", "When", "Please", "Thanks",
                "Haha", "Lol", "Apparently", "Everyone", "Someone", "Forward"}


def signals_from(analysis):
    """The list of real signal ids found in a ContextAnalysis (calm/unclear ones removed)."""
    found = []
    for finding in analysis.categories:
        if finding.category in REAL_SIGNALS and finding.category not in found:
            found.append(finding.category)
    return found


def ripple_settings_from(signals, seed=7):
    """
    Set up the Ripple Simulator from the signals. Returns (RippleSettings, reasons).
    Rules (easy to explain):
      start at share chance 0.35
      a rumour makes forwarding more tempting      +0.25  (and the story is more likely to be edited)
      hurtful / harassing / manipulative words     +0.10
      exclusion                                    +0.10
      (never above 0.9)
    """
    share, reasons = 0.35, ["Starting point: a message has a 35% pull to be forwarded."]
    mutation = 0.1
    if "unverified_rumour" in signals:
        share += 0.25
        mutation = 0.3
        reasons.append("Rumour found: forwarding is more tempting (+25%) and people are more likely to exaggerate it.")
    if {"potentially_hurtful", "harassment_or_threat", "manipulation"} & set(signals):
        share += 0.10
        reasons.append("Hurtful or pressuring words found: more people may pass it on (+10%).")
    if "social_exclusion" in signals:
        share += 0.10
        reasons.append("Exclusion found: the group may go along with it (+10%).")
    return RippleSettings(share_chance=round(min(share, 0.9), 2), mutation_chance=mutation, seed=seed), reasons


def target_name(messages, speakers_ok=True):
    """Guess who the message is about: a capitalised name inside a message that is not a speaker."""
    speakers = {speaker for speaker, _ in messages}
    for _, text in messages:
        for word in re.findall(r"\b[A-Z][a-z]{2,}\b", text):
            if word not in speakers and word not in COMMON_WORDS:
                return word
    return "the Target"


def _key_words(text):
    return {w for w in re.findall(r"[a-z']+", text.lower()) if len(w) > 3}


def extract_rumour_versions(messages):
    """
    Find the rumour in the chat and its later retellings.
    The first message with a rumour pattern is the original. Later messages that share at least
    2 important words with it are treated as later versions. Returns a list of texts (may be < 3).
    """
    rumour_patterns = RULES["unverified_rumour"]
    original = None
    for index, (_, text) in enumerate(messages):
        if any(re.search(p, text, re.IGNORECASE) for p in rumour_patterns):
            original = index
            break
    if original is None:
        return []
    base_words = _key_words(messages[original][1])
    versions = [messages[original][1]]
    for _, text in messages[original + 1:]:
        if len(_key_words(text) & base_words) >= 2:
            versions.append(text)
    return versions


def main_sender(messages):
    """The person who wrote the most hurtful / rumour messages (used as 'side A'). None if nobody."""
    counts = {}
    patterns = [p for category in NEGATIVE + ["unverified_rumour"] for p in RULES[category]]
    for speaker, text in messages:
        if speaker != "(unknown)" and any(re.search(p, text, re.IGNORECASE) for p in patterns):
            counts[speaker] = counts.get(speaker, 0) + 1
    return max(counts, key=counts.get) if counts else None


def account_from_speaker(messages, speaker):
    """Everything one person wrote, as a first-person account (so the AI hears 'their side')."""
    lines = [text for who, text in messages if who == speaker]
    return f"I'm {speaker}. " + " ".join(lines) if lines else ""


def messages_to_repair(messages, limit=2):
    """The hurtful or pressuring messages worth rewriting. Returns (speaker, text) pairs."""
    patterns = [p for category in NEGATIVE for p in RULES[category]]
    picked = []
    for speaker, text in messages:
        if any(re.search(p, text, re.IGNORECASE) for p in patterns):
            picked.append((speaker, text))
        if len(picked) >= limit:
            break
    return picked


def scenario_for(signals):
    """Pick the practice story that matches the strongest signal. Falls back to the first story."""
    bank = load_scenarios()
    by_title = {s.title: s for s in bank}
    for signal, title in SCENARIO_FOR_SIGNAL:
        if signal in signals and title in by_title:
            return by_title[title]
    return bank[0]


def plan_after(settings_extras=None):
    """The 'better response' plan we compare against forwarding: verify first, report, tell an adult, support."""
    return {"action": "verify", "extras": ["report", "adult", "support"]}


def risk_before_after(settings):
    """Run the simulator twice with the SAME people: forward it, versus the better plan."""
    before = simulate(settings, "forward", []).metrics
    plan = plan_after()
    after = simulate(settings, plan["action"], plan["extras"]).metrics
    return before, after


def certainty_change(tracking):
    """From a mutation tracking result: (first, last) certainty score, or None."""
    path = tracking["certainty_path"] if tracking else None
    return (path[0], path[-1]) if path else None


def new_case(conversation, context=""):
    """A fresh, empty case. Everything else is filled in as the student moves through the steps."""
    return {"conversation": conversation, "context": context, "analysis": None, "ripple_action": "forward",
            "ripple_extras": [], "tracking": None, "rumour_outcome": None, "mirror": None,
            "rewrites": [], "scenario": None, "choice": None}


def flag_indices(messages):
    """Which messages (by position) have hurtful words, and which carry a rumour? Used to colour the chat."""
    hurtful_patterns = [p for category in NEGATIVE for p in RULES[category]]
    rumour_patterns = RULES["unverified_rumour"]
    flagged, rumour = [], []
    for index, (_, text) in enumerate(messages):
        if any(re.search(p, text, re.IGNORECASE) for p in hurtful_patterns):
            flagged.append(index)
        elif any(re.search(p, text, re.IGNORECASE) for p in rumour_patterns):
            rumour.append(index)
    return flagged, rumour


def report_summary(case, settings):
    """Collect the numbers for the Case Report card (works even if some steps were skipped)."""
    analysis = case["analysis"].result if case.get("analysis") else None
    before, after = risk_before_after(settings)
    return {
        "signals": signals_from(analysis) if analysis else [],
        "risk_before": before["unresolved_risk"], "risk_after": after["unresolved_risk"],
        "saw_before": before["people_who_saw_it"], "saw_after": after["people_who_saw_it"],
        "people": before["people_in_network"],
        "certainty": certainty_change(case.get("tracking")),
    }


def report_markdown(case, settings):
    """A plain-text report the student can download. Contains only what they typed and what Evrithon found."""
    from core.schemas import CATEGORIES
    summary = report_summary(case, settings)
    analysis = case["analysis"].result if case.get("analysis") else None
    lines = ["# Evrithon case report", "", "_A learning tool. All simulation numbers are hypothetical._", ""]
    lines += ["## What we saw", analysis.summary if analysis else "", ""]
    for signal in summary["signals"]:
        lines.append(f"- {CATEGORIES.get(signal, signal)}")
    lines += ["", "## How far it could spread (simulation)",
              f"- If forwarded: {summary['saw_before']} of {summary['people']} people saw it, unresolved risk {summary['risk_before']}/100",
              f"- With a better plan (verify, report, tell an adult, support): {summary['saw_after']} saw it, risk {summary['risk_after']}/100", ""]
    if summary["certainty"]:
        lines += ["## The rumour", f"Certainty score went from {summary['certainty'][0]} to {summary['certainty'][1]} across versions.", ""]
    lines += ["## A better response"]
    for outcome in case.get("rewrites", []):
        lines.append(f"- Kinder version: {outcome.result.rewrite}")
    if analysis:
        lines += [f"- {step}" for step in analysis.next_steps]
    lines += ["", "If someone is in danger, tell a trusted adult or call 112 (India)."]
    return "\n".join(lines)
