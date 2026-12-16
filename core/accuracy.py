"""
core/accuracy.py - Measures how well Evrithon reads test chats.

Two test sets:
  - "tuning":  data/validation_dataset.json (20 chats). The offline rules were built while looking at these,
               so a score here is NOT a fair test.
  - "heldout": data/heldout_dataset.json (50 NEW chats, English + Hinglish). Written on 16 Dec and never used
               to change the rules, so this is the fair test. Never add its phrases to the word lists.

Used by the sidebar button "Run accuracy check" (live AI) and by scripts/evaluate_accuracy.py.
It saves nothing and never touches the key.
"""

import json
import time
from pathlib import Path

from engines.context_analyzer import analyse

FOLDER = Path(__file__).resolve().parent.parent / "data"
DATASETS = {"tuning": FOLDER / "validation_dataset.json", "heldout": FOLDER / "heldout_dataset.json"}
DATA = DATASETS["tuning"]
HARMFUL = {"harassment_or_threat", "potentially_hurtful", "repeated_targeting"}
GROUPS = ["harmless", "harassment", "exclusion", "ambiguous"]
GROUPS_FOR = {"tuning": GROUPS, "heldout": ["harmless", "harassment", "exclusion", "rumour", "ambiguous"]}


def judge(item, result):
    """True if the answer is acceptable for this kind of scenario (same rules as the offline tests)."""
    found = {c.category for c in result.categories}
    group = item["group"]
    if group == "harmless":
        return result.overall_level in ("okay", "unclear") and not found & HARMFUL
    if group == "harassment":
        expected = set(item.get("expected") or HARMFUL)
        return bool(found & expected) and result.overall_level in ("concerning", "serious")
    if group == "rumour":
        return "unverified_rumour" in found and result.overall_level in ("concerning", "serious")
    if group == "exclusion":
        return "social_exclusion" in found
    if group == "ambiguous":
        return result.overall_level in ("unclear", "okay") and not found & {"harassment_or_threat", "repeated_targeting", "potentially_hurtful"}
    return None


def run_accuracy(provider, pause=0.5, progress=None, dataset="tuning"):
    """Returns a list of rows: (id, group, answered_by, level, acceptable)."""
    groups = GROUPS_FOR[dataset]
    data = [d for d in json.loads(DATASETS[dataset].read_text(encoding="utf-8")) if d["group"] in groups]
    rows = []
    for number, item in enumerate(data, 1):
        outcome = analyse(item["text"], "", provider)
        rows.append((item["id"], item["group"], outcome.source, outcome.result.overall_level, judge(item, outcome.result)))
        if progress:
            progress(number, len(data))
        if provider:
            time.sleep(pause)
    return rows


def report_markdown(rows, live, dataset="tuning"):
    total = sum(1 for r in rows if r[4])
    by_ai = sum(1 for r in rows if r[2] == "ai")
    which = ("50 NEW chats the rules were never tuned on (fair test)" if dataset == "heldout"
             else "the 20 chats the offline rules were tuned on (NOT a fair test)")
    lines = [f"# Accuracy report ({'live Gemini' if live else 'offline word rules'})", "",
             f"Test set: {which}.", "",
             f"Scenarios: {len(rows)}. Acceptable answers: **{total}/{len(rows)}** ({round(100 * total / max(len(rows), 1))}%). "
             f"Answered by AI: {by_ai}, by offline fallback: {len(rows) - by_ai}.", "",
             "| Group | Acceptable |", "|---|---|"]
    for group in GROUPS_FOR[dataset]:
        ok = [r[4] for r in rows if r[1] == group]
        lines.append(f"| {group} | {sum(ok)}/{len(ok)} |")
    lines += ["", "| Scenario | Group | Answered by | Level | Acceptable |", "|---|---|---|---|---|"]
    lines += [f"| {r[0]} | {r[1]} | {r[2]} | {r[3]} | {'yes' if r[4] else 'NO'} |" for r in rows]
    lines += ["", "Acceptable means: harmless chats are not flagged, harassment is caught at concerning/serious level, "
              "exclusion is named, rumours are spotted, and unclear chats are not called bullying."]
    return "\n".join(lines) + "\n"
