"""
core/accuracy.py - Measures how well Evrithon reads the 20 single-chat test scenarios.

Used by the sidebar button "Run accuracy check" (live AI) and by scripts/evaluate_accuracy.py.
It reads data/validation_dataset.json. It saves nothing and never touches the key.
"""

import json
import time
from pathlib import Path

from engines.context_analyzer import analyse

DATA = Path(__file__).resolve().parent.parent / "data" / "validation_dataset.json"
HARMFUL = {"harassment_or_threat", "potentially_hurtful", "repeated_targeting"}
GROUPS = ["harmless", "harassment", "exclusion", "ambiguous"]


def judge(item, result):
    """True if the answer is acceptable for this kind of scenario (same rules as the offline tests)."""
    found = {c.category for c in result.categories}
    group = item["group"]
    if group == "harmless":
        return result.overall_level in ("okay", "unclear") and not found & HARMFUL
    if group == "harassment":
        return bool(found & set(item["expected"])) and result.overall_level in ("concerning", "serious")
    if group == "exclusion":
        return "social_exclusion" in found
    if group == "ambiguous":
        return result.overall_level in ("unclear", "okay") and not found & {"harassment_or_threat", "repeated_targeting", "potentially_hurtful"}
    return None


def run_accuracy(provider, pause=0.5, progress=None):
    """Returns a list of rows: (id, group, answered_by, level, acceptable)."""
    data = [d for d in json.loads(DATA.read_text(encoding="utf-8")) if d["group"] in GROUPS]
    rows = []
    for number, item in enumerate(data, 1):
        outcome = analyse(item["text"], "", provider)
        rows.append((item["id"], item["group"], outcome.source, outcome.result.overall_level, judge(item, outcome.result)))
        if progress:
            progress(number, len(data))
        if provider:
            time.sleep(pause)
    return rows


def report_markdown(rows, live):
    total = sum(1 for r in rows if r[4])
    by_ai = sum(1 for r in rows if r[2] == "ai")
    lines = [f"# Accuracy report ({'live Gemini' if live else 'offline word rules'})", "",
             f"Scenarios: {len(rows)} single-chat ones. Acceptable answers: **{total}/{len(rows)}**. "
             f"Answered by AI: {by_ai}, by offline fallback: {len(rows) - by_ai}.", "",
             "| Group | Acceptable |", "|---|---|"]
    for group in GROUPS:
        ok = [r[4] for r in rows if r[1] == group]
        lines.append(f"| {group} | {sum(ok)}/{len(ok)} |")
    lines += ["", "| Scenario | Group | Answered by | Level | Acceptable |", "|---|---|---|---|---|"]
    lines += [f"| {r[0]} | {r[1]} | {r[2]} | {r[3]} | {'yes' if r[4] else 'NO'} |" for r in rows]
    lines += ["", "Acceptable means: harmless chats are not flagged, harassment is caught at concerning/serious level, "
              "exclusion is named, and unclear chats are not called bullying."]
    return "\n".join(lines) + "\n"
