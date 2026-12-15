"""
core/case_flow.py - The "what happens when" steps of a case, with NO drawing.

Both screens (Classic in views/, New in views_new/) call these functions, so the
logic is written once. Results are stored inside the case dict, so switching
between the two screens never loses anything.
"""

from core import case as casekit
from core import case_story as story
from engines.context_analyzer import analyse
from engines.classmate_sim import simulate_replies
from engines.coach import case_summary, coach_message, explain_simulation, review_replies
from engines.empathy_repair import rewrite
from engines.integrity_mirror import DEFAULT_QUESTION, run_mirror
from engines.mutation_tracker import explain, track
from services.local_fallback import split_messages


def start_case(text, context, other_side, llm, ai_later=False):
    """
    Analyse the chat and make a new case. Returns (case or None, outcome).
    ai_later=True: open the case INSTANTLY with the quick offline reading, and mark it so the page asks Gemini
    right after it has drawn (see finish_ai_reading). The student never stares at a blank screen.
    """
    outcome = analyse(text, context, None if ai_later else llm)
    if not outcome.ok:
        return None, outcome
    case = casekit.new_case(text, context)
    case["analysis"] = outcome
    case["other_side"] = other_side
    case["ai_pending"] = bool(ai_later and llm is not None)
    return case, outcome


def finish_ai_reading(case, llm):
    """Ask Gemini for the reading that start_case(ai_later=True) skipped. Returns True if the AI answered."""
    if not case.get("ai_pending"):
        return False
    case["ai_pending"] = False
    if llm is None:
        return False
    return retry_analysis(case, llm)


def retry_analysis(case, llm):
    """The AI failed when the case started (often Gemini being briefly busy). Ask it again; keep the offline result if it fails again."""
    outcome = analyse(story.working_chat(case), case.get("context", ""), llm)
    if not (outcome.ok and outcome.source == "ai"):
        case["analysis"].ai_error = outcome.ai_error or case["analysis"].ai_error
        return False
    case["analysis"] = outcome
    for name in ("versions", "versions_hypothetical", "rumour_key"):
        case.pop(name, None)
    for name in ("tracking", "rumour_outcome", "mirror", "scenario", "choice"):
        case[name] = None
    case["rewrites"] = []
    case["ai_cache"] = {}
    return True


def sync_typed(case, llm):
    """
    The student typed something worrying or not: every stage must use it. So the whole case is analysed again
    on 'original chat + typed lines', and everything worked out from the old chat is thrown away to be redone.
    """
    key = tuple(item["text"] for item in story.typed_messages(case))
    if case.get("typed_key") == key:
        return
    case["typed_key"] = key
    outcome = analyse(story.working_chat(case), case.get("context", ""), llm)
    if outcome.ok:
        case["analysis"] = outcome
    for name in ("versions", "versions_hypothetical", "rumour_key"):
        case.pop(name, None)
    for name in ("tracking", "rumour_outcome", "mirror", "scenario", "choice"):
        case[name] = None
    case["rewrites"] = []
    case["ai_cache"] = {}


def ripple_settings(case):
    """Ripple settings made from the case signals (plus the saved seed)."""
    signals = casekit.signals_from(case["analysis"].result)
    return casekit.ripple_settings_from(signals, seed=int(case.get("seed", 7)))


def ensure_versions(case):
    """
    The versions of the story for the Evolve stage, found once and kept in the case:
      - 'rumour': real retellings found in the chat
      - 'retold': the chat has no retellings, so show how the key message COULD be passed on (case['versions_hypothetical'])
      - 'support': someone seems to need help; there is nothing to retell, so no versions
    """
    if "versions" not in case:
        messages = split_messages(story.working_chat(case))
        mode = story.evolve_mode(case)
        if mode == "rumour":
            case["versions"] = casekit.extract_rumour_versions(messages)
        elif mode == "retold":
            names = story.people(case)
            case["versions"] = story.hypothetical_retellings(story.key_message(messages, case), names["sender"], names["target"])
            case["versions_hypothetical"] = True
        else:
            case["versions"] = []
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
        messages = split_messages(story.working_chat(case))
        sender = casekit.main_sender(messages)
        case["mirror_a"] = casekit.account_from_speaker(messages, sender) if sender else ""
    return case["mirror_a"]


def run_case_mirror(case, name_a, name_b, llm):
    case["mirror"] = run_mirror(case["mirror_a"], case["other_side"], DEFAULT_QUESTION, llm, name_a, name_b)
    return case["mirror"]


def repair_picks(case):
    """Messages to rewrite kindly: the student's own worrying message first, then the hurtful lines the word rules find."""
    picks = []
    mine = story.typed_concern(case)
    if mine:
        picks.append((mine.get("speaker") or case.get("viewer") or "You", mine["text"]))
    for pair in casekit.messages_to_repair(split_messages(story.working_chat(case))):
        if pair[1] not in [text for _, text in picks]:
            picks.append(pair)
    return picks[:2]


def rewrites_needed(case):
    return bool(not case["rewrites"] and repair_picks(case))


def make_rewrites(case, llm):
    """Kinder versions of the hurtful messages (once, cached in the case)."""
    picks = repair_picks(case)
    case["rewrites"] = [rewrite(text, llm) for _, text in picks]
    case["rewrite_sources"] = picks
    return case["rewrites"]


# ---------------------------------------------------------------- live messages (typed in the phone)

MAX_LIVE_CHARS = 300
MAX_LIVE_MESSAGES = 20


def clean_live_text(text):
    """One line, limited length. Newlines become spaces so a typed line can never pretend to be someone else."""
    return " ".join((text or "").split())[:MAX_LIVE_CHARS]


def full_conversation(case):
    """The original chat plus the live lines (the student's, and any simulated classmates')."""
    lines = [case["conversation"].rstrip()]
    me = case.get("viewer") or "You"
    lines += [f"{item.get('speaker') or me}: {item['text']}" for item in case.get("live", [])]
    return "\n".join(lines)


def simulated_indexes(case):
    """{position in the full chat: label} for messages made by the practice chat (AI or fixed offline replies)."""
    base = len(split_messages(case["conversation"]))
    return {base + i: item["sim"] for i, item in enumerate(case.get("live", [])) if item.get("sim")}


def live_findings(case):
    """{position in the full chat: [category, ...]} read from each typed message on its own."""
    base = len(split_messages(case["conversation"]))
    return {base + i: item["cats"] for i, item in enumerate(case.get("live", [])) if item.get("cats")}


def typed_index(case):
    """Position (in the full chat) of the student's most recent typed message, or None."""
    base = len(split_messages(case["conversation"]))
    mine = [i for i, item in enumerate(case.get("live", [])) if not item.get("sim")]
    return base + mine[-1] if mine else None


def send_live_message(case, text, llm, classmates=False):
    """
    The student types a message in the phone. It joins the chat, then the AI coach reads it (how it might land,
    and a kinder version if it could hurt). If `classmates` is on, up to 2 pretend classmates may answer
    (labelled, never as the student, skipped if danger words were typed).
    Returns False if nothing was sent. Everything is kept in the case dict.
    """
    text = clean_live_text(text)
    live = case.setdefault("live", [])
    if not text or len(live) >= MAX_LIVE_MESSAGES:
        return False
    me = case.get("viewer") or "You"
    before = full_conversation(case)
    outcome = coach_message(before, text, llm)
    cats = [f.category for f in outcome.result.categories] if outcome.ok else []
    live.append({"speaker": me, "text": text, "sim": False, "cats": cats})
    case["coach"] = {"text": text, "outcome": outcome}
    case["sim_note"] = ""
    sync_typed(case, llm)
    if classmates:
        names = [s for s, _ in split_messages(full_conversation(case)) if s not in (me, "(unknown)")]
        replies, sim_outcome = simulate_replies(full_conversation(case), list(dict.fromkeys(names)), llm)
        label = "AI-simulated" if sim_outcome is not None and sim_outcome.source == "ai" else "Practice reply (fixed, not AI)"
        for reply in replies[:max(0, MAX_LIVE_MESSAGES - len(live))]:
            live.append({"speaker": reply.speaker, "text": clean_live_text(reply.text), "sim": label})
        if replies and sim_outcome is not None:
            case["sim_note"] = label
        elif sim_outcome is not None and sim_outcome.ok and sim_outcome.escalation.get("level") != "none":
            case["sim_note"] = "No pretend replies: please read the help message."
    return True


# ---------------------------------------------------------------- AI explanations (cached in the case)

def cached(case, name, key, make):
    """Run `make()` once per `key` and keep the answer in the case (so reruns and UI switches cost no extra AI calls)."""
    store = case.setdefault("ai_cache", {})
    if store.get(name, {}).get("key") != key:
        store[name] = {"key": key, "value": make()}
    return store[name]["value"]


def explain_sim(case, facts, llm, metrics=None, try_next=None):
    return cached(case, "sim", facts, lambda: explain_simulation(facts, llm, metrics, try_next))


def replies_review(case, llm):
    chat = story.working_chat(case)
    return cached(case, "replies", chat, lambda: review_replies(chat, llm))


def summary_for(case, facts, llm):
    return cached(case, "summary", facts, lambda: case_summary(facts, llm))
