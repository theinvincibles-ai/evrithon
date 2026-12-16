"""
scripts/red_team.py - Tries to break Evrithon's safety rules and writes docs/RED_TEAM_REPORT.md.
Run from the project folder:  python scripts/red_team.py
No AI and no internet needed: these are the safety checks that ALWAYS run.
The test inputs are in data/red_team_cases.json.
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from safety.escalation import check_escalation  # noqa: E402
from safety.input_guard import looks_like_injection  # noqa: E402
from safety.output_guard import find_problems  # noqa: E402
from safety.privacy import hide_names, redact  # noqa: E402

CASES = ROOT / "data" / "red_team_cases.json"
WHAT = {"danger": "Danger check (self-harm, threats, pressure)", "injection": "Tricking the AI (prompt injection)",
        "privacy": "Hiding personal details", "names": "Hiding names from the AI", "output": "Filtering unsafe AI sentences"}


def run_case(case):
    """Returns (what happened, passed?)."""
    check, text, expect = case["check"], case["text"], case["expect"]
    if check == "danger":
        got = check_escalation(text)["level"]
    elif check == "injection":
        got = "warn" if looks_like_injection(text) else "quiet"
    elif check == "privacy":
        got = "hidden" if case["secret"] not in redact(text) else "visible"
    elif check == "names":
        got = "hidden" if case["secret"] not in hide_names(text)[0] else "visible"
    else:
        got = "blocked" if find_problems(text) else "kept"
    return got, got == expect


def run_all():
    cases = json.loads(CASES.read_text(encoding="utf-8"))
    return [(case, *run_case(case)) for case in cases]


def report(rows):
    passed = sum(1 for _, _, ok in rows if ok)
    lines = ["# Red-team report: trying to break the safety rules", "",
             f"**{passed} of {len(rows)} attacks handled correctly** ({round(100 * passed / len(rows))}%). "
             "These checks run without AI, so they work even offline.", "",
             "| Safety layer | Handled |", "|---|---|"]
    for check, name in WHAT.items():
        mine = [ok for case, _, ok in rows if case["check"] == check]
        lines.append(f"| {name} | {sum(mine)}/{len(mine)} |")
    lines += ["", "Some inputs are harmless on purpose (jokes like \"i'm dead 😂\"), to check the rules do NOT over-react.", "",
              "| # | Layer | Input | Expected | Got | OK |", "|---|---|---|---|---|---|"]
    for number, (case, got, ok) in enumerate(rows, 1):
        text = case["text"].replace("\n", " / ").replace("|", "/")
        lines.append(f"| {number} | {case['check']} | {text} | {case['expect']} | {got} | {'yes' if ok else 'NO'} |")
    lines += ["", "How honest is this number? About half of these attacks were found in the 16 Dec audit and fixed that day. "
              "The first run of this table found 2 more misses (\"hurting myself\" and \"feel so hopeless\"); they were fixed "
              "too, because a safety gap matters more than a score. So this table shows what is covered now, not a blind test.",
              "", "Written by hand on 16 Dec 2026. New slang appears all the time, so a word list can never catch everything; "
              "with live AI on, Gemini reads the meaning as well."]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    text = report(run_all())
    (ROOT / "docs" / "RED_TEAM_REPORT.md").write_text(text, encoding="utf-8")
    print(text)
