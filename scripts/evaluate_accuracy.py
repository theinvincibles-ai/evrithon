"""
scripts/evaluate_accuracy.py - Measures how well Evrithon reads the 30 test scenarios.

Run it from the project folder:
    python scripts/evaluate_accuracy.py            # live Gemini (needs GEMINI_API_KEY in your environment)
    python scripts/evaluate_accuracy.py --offline  # the offline word rules only

It writes docs/ACCURACY_REPORT.md. The key is never printed or saved.
The scenarios are the same 30 in data/validation_dataset.json that the tests use.
"""

import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from engines.context_analyzer import analyse  # noqa: E402
from services.llm_provider import get_provider  # noqa: E402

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


def main():
    offline = "--offline" in sys.argv
    provider = None if offline else get_provider()
    if provider is None and not offline:
        print("No Gemini key found. Set GEMINI_API_KEY, or run with --offline.")
        return 1
    data = json.loads((ROOT / "data" / "validation_dataset.json").read_text(encoding="utf-8"))
    rows, per_group = [], {}
    for item in data:
        if item["group"] not in GROUPS:
            continue
        outcome = analyse(item["text"], "", provider)
        ok = judge(item, outcome.result)
        rows.append((item["id"], item["group"], outcome.source, outcome.result.overall_level, ok))
        per_group.setdefault(item["group"], []).append(ok)
        time.sleep(0.5 if provider else 0)
    total = sum(1 for r in rows if r[4])
    ai_count = sum(1 for r in rows if r[2] == "ai")
    mode = "live Gemini" if provider else "offline word rules"
    lines = [f"# Accuracy report ({mode})", "",
             f"Scenarios: {len(rows)} (the 20 single-chat ones; rumour and two-sides scenarios have their own tests). Acceptable answers: **{total}/{len(rows)}**. "
             f"Answered by AI: {ai_count}, by offline fallback: {len(rows) - ai_count}.", "",
             "| Group | Acceptable |", "|---|---|"]
    for group in GROUPS:
        results = per_group.get(group, [])
        lines.append(f"| {group} | {sum(results)}/{len(results)} |")
    lines += ["", "| Scenario | Group | Answered by | Level | Acceptable |", "|---|---|---|---|---|"]
    lines += [f"| {r[0]} | {r[1]} | {r[2]} | {r[3]} | {'yes' if r[4] else 'NO'} |" for r in rows]
    lines += ["", "Acceptable means: harmless chats are not flagged, harassment is caught at concerning/serious level, "
              "exclusion is named, and unclear chats are not called bullying."]
    name = "ACCURACY_REPORT_OFFLINE.md" if offline else "ACCURACY_REPORT.md"
    (ROOT / "docs" / name).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines[:12]))
    print(f"\nWritten to docs/{name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
