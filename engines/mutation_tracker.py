"""
engines/mutation_tracker.py - MODULE C: Rumour Mutation Tracker.

You give the ORIGINAL statement and two or more LATER versions.
Part 1 (no AI, always the same answer): the code compares each version with the one
before it, word by word, and checks for:
  added / removed words, more certainty, removed doubt, exaggeration, minimising,
  a changed source ("who said it"), changed numbers, flipped negatives (not/never),
  and pressure words ("share before it's deleted!").
Part 2 (AI, optional): Gemini explains in plain words how the meaning changed.

Comparing versions is NOT fact-checking. A story changing doesn't prove it is true or false.
"""

import difflib
import html
import re

from core import orchestrator
from core.schemas import MutationExplanation

CERTAINTY = ["definitely", "confirmed", "for sure", "100%", "proof", "proven", "fact", "everyone knows",
             "it's true", "is true", "no doubt", "certainly", "obviously", "officially", "guaranteed"]
HEDGES = ["maybe", "might", "may", "i think", "heard", "apparently", "possibly", "rumour", "rumor",
          "not sure", "could", "perhaps", "someone said", "i guess", "probably", "allegedly"]
INTENSIFIERS = ["very", "totally", "always", "never", "all", "everyone", "everybody", "huge", "completely",
                "worst", "entire", "whole", "massive", "extremely", "every"]
MINIMISERS = ["just", "only", "a little", "no big deal", "only joking", "slightly", "a bit", "kind of"]
SOURCES = ["someone", "a friend", "my friend", "my cousin", "teacher", "principal", "police", "news", "sources",
           "doctor", "parents", "my mom", "my dad", "senior", "everyone", "the school", "a video", "instagram",
           "whatsapp", "youtube"]
PRESSURE = ["urgent", "share now", "forward", "before it's deleted", "before it gets deleted", "shocking",
            "exposed", "must see", "breaking", "spread"]
NEGATIONS = ["not", "no", "never", "n't", "didn't", "doesn't", "isn't", "wasn't"]


def words(text):
    return re.findall(r"[\w'%]+|[^\w\s]", text.lower())


def term_pattern(term):
    """Match a whole word or phrase only (so 'very' is not found inside 'every')."""
    term = term.strip()
    start = r"\b" if term[0].isalnum() else ""
    end = r"\b" if term[-1].isalnum() else ""
    return start + re.escape(term) + end


def count_terms(text, terms):
    lowered = text.lower()
    return sum(len(re.findall(term_pattern(term), lowered)) for term in terms)


def found_terms(text, terms):
    lowered = text.lower()
    return sorted({term.strip() for term in terms if re.search(term_pattern(term), lowered)})


def numbers_in(text):
    return [float(n) for n in re.findall(r"\d+(?:\.\d+)?", text)]


def compare_two(old, new):
    """Compare two versions. Returns a dict of findings (all worked out by code, not AI)."""
    old_words, new_words = words(old), words(new)
    matcher = difflib.SequenceMatcher(a=old_words, b=new_words, autojunk=False)
    added, removed = [], []
    for tag, a1, a2, b1, b2 in matcher.get_opcodes():
        if tag in ("replace", "delete"):
            removed.append(" ".join(old_words[a1:a2]))
        if tag in ("replace", "insert"):
            added.append(" ".join(new_words[b1:b2]))

    changes = []
    certainty_change = count_terms(new, CERTAINTY) - count_terms(old, CERTAINTY)
    hedge_change = count_terms(new, HEDGES) - count_terms(old, HEDGES)
    if certainty_change > 0:
        changes.append(("More certainty", f"New sure-sounding words: {', '.join(found_terms(new, CERTAINTY))}"))
    if hedge_change < 0:
        changes.append(("Doubt removed", f"Fewer 'maybe' words (was {count_terms(old, HEDGES)}, now {count_terms(new, HEDGES)})"))
    if hedge_change > 0 and certainty_change <= 0:
        changes.append(("More caution", "More 'maybe' words were added"))

    if count_terms(new, INTENSIFIERS) > count_terms(old, INTENSIFIERS) or new.count("!") > old.count("!"):
        strong = ", ".join(found_terms(new, INTENSIFIERS)) or "!"
        changes.append(("Exaggeration", "More strong words or exclamation marks: " + strong))
    if count_terms(new, MINIMISERS) > count_terms(old, MINIMISERS):
        changes.append(("Minimising", "Words that make it sound smaller: " + ", ".join(found_terms(new, MINIMISERS))))

    old_sources, new_sources = set(found_terms(old, SOURCES)), set(found_terms(new, SOURCES))
    if old_sources != new_sources:
        changes.append(("Source changed", f"Who said it: {', '.join(sorted(old_sources)) or 'nobody named'} -> "
                                          f"{', '.join(sorted(new_sources)) or 'nobody named'}"))

    old_numbers, new_numbers = numbers_in(old), numbers_in(new)
    if old_numbers != new_numbers:
        changes.append(("Numbers changed", f"{old_numbers or 'none'} -> {new_numbers or 'none'}"))

    old_neg = sum(1 for w in old_words if w in NEGATIONS or w.endswith("n't"))
    new_neg = sum(1 for w in new_words if w in NEGATIONS or w.endswith("n't"))
    if (old_neg % 2) != (new_neg % 2):
        changes.append(("Possible meaning flip", "A 'not / never / no' was added or removed - this can reverse the meaning"))

    if count_terms(new, PRESSURE) > count_terms(old, PRESSURE):
        changes.append(("Pressure to share", "Urgent or 'share now' words were added: " + ", ".join(found_terms(new, PRESSURE))))

    new_details = [a for a in added if len(a.split()) >= 2]
    if new_details:
        changes.append(("Details added", "New words: " + "; ".join(new_details[:3])))
    if removed and not added:
        changes.append(("Details removed", "Words were removed: " + "; ".join(removed[:3])))

    return {
        "word_similarity": round(100 * matcher.ratio()),
        "added": added,
        "removed": removed,
        "changes": changes,
        "highlight_html": highlight(old_words, new_words, matcher),
    }


def highlight(old_words, new_words, matcher):
    """Make HTML where removed words are red & crossed out and added words are green."""
    parts = []
    for tag, a1, a2, b1, b2 in matcher.get_opcodes():
        if tag == "equal":
            parts.append(html.escape(" ".join(new_words[b1:b2])))
        if tag in ("replace", "delete"):
            parts.append(f"<del style='background:#ffe3e3;color:#c92a2a'>{html.escape(' '.join(old_words[a1:a2]))}</del>")
        if tag in ("replace", "insert"):
            parts.append(f"<ins style='background:#d3f9d8;color:#2b8a3e;text-decoration:none'>{html.escape(' '.join(new_words[b1:b2]))}</ins>")
    return " ".join(p for p in parts if p)


def track(versions):
    """Compare every version with the one before it, and the last one with the original."""
    versions = [v.strip() for v in versions if v and v.strip()]
    if len(versions) < 3:
        raise ValueError("Please give the original and at least two later versions.")
    steps = [compare_two(versions[i - 1], versions[i]) for i in range(1, len(versions))]
    overall = compare_two(versions[0], versions[-1])
    certainty_path = [count_terms(v, CERTAINTY) - count_terms(v, HEDGES) for v in versions]
    return {"versions": versions, "steps": steps, "overall": overall, "certainty_path": certainty_path}


# ---------------- AI explanation (optional) ----------------

TASK = """These are versions of the same message as it was passed on (Version 1 is the earliest given).
Rule-based code already found these changes (trust them as a starting point): {findings}
Explain to a 12-year-old, simply:
- overall_change: how the meaning changed from the first to the last version (2-3 sentences).
- step_explanations: one short sentence per step (Version 1->2, 2->3, ...).
- questions_to_ask: 2-4 questions a careful reader should ask before believing or sharing it.
Do NOT say whether the claim is true or false - you cannot check that. Do not invent where it came from."""


def explain(tracking, provider):
    findings = "; ".join(
        f"Step {i + 1}: " + (", ".join(name for name, _ in step["changes"]) or "small wording changes")
        for i, step in enumerate(tracking["steps"]))
    texts = {f"Version {i + 1}": v for i, v in enumerate(tracking["versions"])}

    def ai(provider, clean):
        return provider.generate(TASK.format(findings=findings), list(clean.items()), MutationExplanation)

    def offline(clean):
        lines = []
        for i, step in enumerate(tracking["steps"]):
            names = [name.lower() for name, _ in step["changes"]] or ["small wording changes"]
            lines.append(f"Version {i + 1} -> {i + 2}: {', '.join(names)} ({step['word_similarity']}% of words kept).")
        overall = [name.lower() for name, _ in tracking["overall"]["changes"]]
        return MutationExplanation(
            overall_change=("From the first to the last version: " + ", ".join(overall) + "."
                            if overall else "The wording changed but the rules found no major change in meaning.")
            + " (Offline rules: this lists word patterns, it does not understand meaning.)",
            step_explanations=lines,
            questions_to_ask=["Who said this first, and how do they know?", "Which version is closest to the original?",
                              "Did anyone add certainty or details without new evidence?",
                              "Could sharing this hurt someone if it's wrong?"],
        )

    return orchestrator.run(texts, ai, offline, provider)
