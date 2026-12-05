"""
core/case_flow.py - The "what happens when" steps of a case, with NO drawing.

Both screens (Classic in views/, New in views_new/) call these functions, so the
logic is written once. Results are stored inside the case dict, so switching
between the two screens never loses anything.
"""

from core import case as casekit
from engines.context_analyzer import analyse
from engines.empathy_repair import rewrite
from engines.integrity_mirror import DEFAULT_QUESTION, run_mirror
from engines.mutation_tracker import explain, track
from services.local_fallback import split_messages


def start_case(text, context, other_side, llm):
    """Analyse the chat and make a new case. Returns (case or None, outcome)."""
    outcome = analyse(text, context, llm)
    if not outcome.ok:
        return None, outcome
    case = casekit.new_case(text, context)
    case["analysis"] = outcome
    case["other_side"] = other_side
    return case, outcome


def ripple_settings(case):
    """Ripple settings made from the case signals (plus the saved seed)."""
    signals = casekit.signals_from(case["analysis"].result)
    return casekit.ripple_settings_from(signals, seed=int(case.get("seed", 7)))


def ensure_versions(case):
    """Find the rumour versions in the chat once, and keep them in the case."""
    if "versions" not in case:
        case["versions"] = casekit.extract_rumour_versions(split_messages(case["conversation"]))
    return case["versions"]


def rumour_needs_explaining(case):
    return case.get("rumour_key") != tuple(case.get("versions", []))


def track_rumour(case):
    """Compare the versions (plain code). Needs at least 3 versions."""
    case["tracking"] = track(case["versions"])
    return case["tracking"]


def explain_rumour(case, llm):
    """Ask for the explanation, once per set of versions (cached in the case)."""
    case["rumour_outcome"] = explain(case["tracking"], llm)
    case["rumour_key"] = tuple(case["versions"])
    return case["rumour_outcome"]


def ensure_mirror_account(case):
    """Side A's account, made from the main sender's lines (once)."""
    if "mirror_a" not in case:
        messages = split_messages(case["conversation"])
        sender = casekit.main_sender(messages)
        case["mirror_a"] = casekit.account_from_speaker(messages, sender) if sender else ""
    return case["mirror_a"]


def run_case_mirror(case, name_a, name_b, llm):
    case["mirror"] = run_mirror(case["mirror_a"], case["other_side"], DEFAULT_QUESTION, llm, name_a, name_b)
    return case["mirror"]


def rewrites_needed(case):
    return bool(not case["rewrites"] and casekit.messages_to_repair(split_messages(case["conversation"])))


def make_rewrites(case, llm):
    """Kinder versions of the hurtful messages (once, cached in the case)."""
    picks = casekit.messages_to_repair(split_messages(case["conversation"]))
    case["rewrites"] = [rewrite(text, llm) for _, text in picks]
    case["rewrite_sources"] = picks
    return case["rewrites"]
