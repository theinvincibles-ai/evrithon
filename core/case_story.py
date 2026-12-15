"""
core/case_story.py - The thread that connects the six stages of a case. No drawing, no AI.

It answers: who is who in this chat, which message is the one to follow, how could a story be retold,
and what did the previous stage find (the "From the last stage" strip).
"""

import re

from core import case as casekit
from core.schemas import CATEGORIES
from services.local_fallback import NEGATIVE, RULES, split_messages

DISTRESS = RULES["emotional_distress"]
CONCERNING = {"harassment_or_threat", "potentially_hurtful", "social_exclusion", "manipulation", "unverified_rumour",
              "repeated_targeting", "emotional_distress"}


def typed_messages(case):
    """The student's own typed messages (never the pretend classmates' replies)."""
    return [item for item in case.get("live", []) if not item.get("sim")]


def working_chat(case):
    """The chat every stage works from: the original lines plus what the student typed. Pretend replies are left out."""
    me = case.get("viewer") or "You"
    lines = [case["conversation"].rstrip()]
    lines += [f"{item.get('speaker') or me}: {item['text']}" for item in typed_messages(case)]
    return "\n".join(lines)


def typed_concern(case):
    """The student's latest typed message that the coach found worrying (so the stages follow it), or None."""
    worrying = [item for item in typed_messages(case) if set(item.get("cats", [])) & CONCERNING]
    return worrying[-1] if worrying else None


def _mentioned(messages, sender):
    """The name most often mentioned by someone else (a speaker or not), ignoring the sender. None if no one."""
    speakers = {sp for sp, _ in messages}
    counts = {}
    for author, text in messages:
        for word in re.findall(r"\b[A-Z][a-z]{2,}\b", text):
            if word in casekit.COMMON_WORDS or word == author or word == sender:
                continue
            counts[word] = counts.get(word, 0) + 1
    # a capitalised word counts only if it looks like a person: a speaker, or not at the start of a sentence
    people_words = {w: n for w, n in counts.items() if w in speakers or _inside_sentence(messages, w)}
    return max(people_words, key=people_words.get) if people_words else None


def _inside_sentence(messages, word):
    return any(re.search(r"\S\s+" + word + r"\b", text) for _, text in messages)


def target_person(messages):
    """
    Who is this about? (1) the name others mention most, (2) someone who sounds distressed,
    (3) whoever answered right after the first hurtful message. Falls back to 'the Target'.
    """
    sender = casekit.main_sender(messages)
    mentioned = _mentioned(messages, sender)
    if mentioned:
        return mentioned
    for speaker, text in messages:
        if speaker != "(unknown)" and any(re.search(p, text, re.IGNORECASE) for p in DISTRESS):
            return speaker
    hurtful = [p for category in NEGATIVE for p in RULES[category]]
    for index, (speaker, text) in enumerate(messages):
        if speaker == sender and any(re.search(p, text, re.IGNORECASE) for p in hurtful):
            for later, _ in messages[index + 1:]:
                if later not in (sender, "(unknown)"):
                    return later
            break
    return "the Target"


def sender_person(messages, target=None, viewer=None):
    """The person who started the trouble. If nobody wrote hurtful words: the last speaker who is neither target nor viewer."""
    sender = casekit.main_sender(messages)
    if sender and sender != target:
        return sender
    for speaker, _ in reversed(messages):
        if speaker not in (target, viewer, "(unknown)"):
            return speaker
    return sender


def people(case):
    """{'sender', 'target', 'you'}: real names from the chat (or generic words if unknown)."""
    messages = split_messages(working_chat(case))
    viewer = case.get("viewer")
    mine = typed_concern(case)
    if mine:
        # The student typed the worrying message, so it is the one followed. The person it is aimed at is whoever spoke just before.
        speaker = mine.get("speaker") or viewer or "You"
        position = max(i for i, (name, text) in enumerate(messages) if text == mine["text"])
        before = [name for name, _ in messages[:position] if name not in (speaker, "(unknown)")]
        target = before[-1] if before else target_person(messages[:position] or messages)
        return {"target": target, "sender": speaker, "you": viewer or "You"}
    target = target_person(messages)
    return {"target": target, "sender": sender_person(messages, target, viewer) or "the Sender", "you": viewer or "You"}


def key_message(messages, case=None):
    """The message to follow through the stages: the student's own worrying message, else the rumour's first line,
    else the most hurtful, else the sad one, else the last."""
    mine = typed_concern(case) if case else None
    if mine:
        return mine["text"]
    versions = casekit.extract_rumour_versions(messages)
    if versions:
        return versions[0]
    picks = casekit.messages_to_repair(messages, limit=1)
    if picks:
        return picks[0][1]
    for _, text in messages:
        if any(re.search(p, text, re.IGNORECASE) for p in DISTRESS):
            return text
    return messages[-1][1] if messages else ""


def evolve_mode(case):
    """'rumour' (the chat has real retellings), 'support' (someone seems to need help) or 'retold' (could be passed on)."""
    messages = split_messages(working_chat(case))
    if typed_concern(case):
        return "retold"     # the student's own message is the one to follow
    if len(casekit.extract_rumour_versions(messages)) >= 3:
        return "rumour"
    signals = casekit.signals_from(case["analysis"].result) if case.get("analysis") else []
    if "emotional_distress" in signals and not casekit.messages_to_repair(messages, limit=1):
        return "support"
    return "retold"


def hypothetical_retellings(text, sender="someone", target="them"):
    """
    Three versions of a hurtful message as it MIGHT be passed on: the original, second-hand, then exaggerated
    with pressure to share. Fixed rules, so the same every time. Always shown as 'what could happen'.
    """
    text = text.strip()
    quote = text.rstrip(".!? ")
    return [text,
            f"Someone said {sender} told {target}: “{quote}”",
            f"Everyone knows what {sender} said about {target}: “{quote}”, and it's definitely true. Send this to everyone!"]


def narrate(text, names):
    """Put real names into a simulation sentence ('The Sender posts...' -> 'Neil (the Sender) posts...')."""
    out = re.sub(r"\b[Tt]he Sender\b", f"{names['sender']} (the Sender)", text)
    out = re.sub(r"\b[Tt]he Target\b|\bTarget\b", f"{names['target']} (the Target)", out)
    if names["you"] != "You":
        out = re.sub(r"\bYou\b(?!r)", f"{names['you']} (you)", out)
    return out


def role_labels(names):
    """Dot labels for the network picture."""
    return {"Sender": f"{names['sender']} (Sender)", "Target": f"{names['target']} (Target)", "You": f"{names['you']} (You)"}


def chain_note(case, step):
    """One or two plain sentences: what the previous stage found, and why this stage matters. step = stage index 1..5."""
    result = case["analysis"].result if case.get("analysis") else None
    if result is None:
        return ""
    names = people(case)
    signals = [CATEGORIES.get(s, s).lower() for s in casekit.signals_from(result)] or ["no clear signs of harm"]
    key = key_message(split_messages(working_chat(case)), case)
    quote = f"“{key[:80]}{'…' if len(key) > 80 else ''}”"
    if step == 1:
        return (f"Understand found {', '.join(signals)}. So the pretend class below is set up to react strongly, and the message "
                f"we follow is {quote} from {names['sender']}, about {names['target']}.")
    if step == 2:
        settings, _ = casekit.ripple_settings_from(casekit.signals_from(result), seed=int(case.get("seed", 7)))
        before, after = casekit.risk_before_after(settings)
        reach = f"Trace showed that if {quote} is forwarded it could reach {before['people_who_saw_it']} of {before['people_in_network']} people. "
        mode = evolve_mode(case)
        if mode == "support":
            return reach + "This chat is about someone who may need support, so next we look at which replies help and which hurt."
        if mode == "rumour":
            return reach + "Now follow the real retellings in your chat and see how the story changed."
        return reach + "Your chat has no retellings, so next you see how this message could change if it were passed on."
    if step == 3 and evolve_mode(case) == "support":
        return (f"The replies stage looked at what helped and what hurt after {names['target']} reached out. Now we test the AI "
                f"itself: does it take sides when it hears {names['sender']}'s story and {names['target']}'s story?")
    if step == 3:
        cert = casekit.certainty_change(case.get("tracking"))
        change = f" The story went from certainty {cert[0]} to {cert[1]}." if cert else ""
        return (f"Evolve followed {quote}.{change} Now we test the AI itself: does it take sides when it hears "
                f"{names['sender']}'s story and {names['target']}'s story?")
    if step == 4:
        mirror = case.get("mirror")
        ran = " The AI check is done." if mirror is not None and getattr(mirror, "ok", False) else ""
        return (f"Question used both sides of this chat.{ran} Now repair: rewrite what {names['sender']} sent in a kinder way "
                f"and practise a real choice.")
    if step == 5:
        return (f"This report brings together all five stages: what Understand found, how far it could spread, how the story "
                f"changed, the AI check and your kinder response.")
    return ""


def two_sides(case):
    """(name_a, account_a, name_b, account_b): both sides pulled from the chat. B uses the example's own account if it has one."""
    messages = split_messages(working_chat(case))
    names = people(case)
    a_name = names["sender"] if names["sender"] != "the Sender" else ""
    b_name = names["target"] if names["target"] != "the Target" else ""
    a_account = casekit.account_from_speaker(messages, a_name) if a_name else ""
    b_account = case.get("other_side") or (casekit.account_from_speaker(messages, b_name) if b_name else "")
    return a_name, a_account, b_name, b_account


def simulation_facts(action_label, extras_labels, metrics, rows, try_next=None):
    """
    Plain-text facts for the AI coach. Every number here was made by the fixed simulation rules.
    PRIVACY: only roles (the Sender, the Target, You) and numbers. No real names and no chat messages are sent.
    """
    parts = metrics.get("risk_parts", {})
    lines = ["The Sender posted a hurtful, unverified message about the Target in a pretend class chat. You are the student choosing what to do.",
             f"Choice: {action_label}." + (f" Also: {', '.join(extras_labels)}." if extras_labels else ""),
             f"Result: {metrics['people_who_saw_it']} of {metrics['people_in_network']} people saw it over {metrics['spread_steps']} steps, "
             f"{metrics['people_who_forwarded']} forwarded it, {metrics['saw_changed_version']} saw a changed version, "
             f"unresolved risk {metrics['unresolved_risk']} out of 100. "
             f"The Target {'saw it' if metrics['target_saw_it'] else 'did not see it'} and "
             f"{'was' if metrics['target_supported'] else 'was not'} supported.",
             f"Score parts: people who saw it {parts.get('saw_it', 0)}, changed version {parts.get('changed_version', 0)}, "
             f"Target saw it with no support {parts.get('target_alone', 0)}, nobody reported or told an adult {parts.get('nobody_reported', 0)}."]
    lines += [f"Other choice '{r['label']}': {r['saw']} people saw it, risk {r['risk']}." for r in rows]
    if try_next:
        lines.append(f"Try next: {try_next['label']}: {try_next['metrics']['people_who_saw_it']} people saw it, "
                     f"risk {try_next['metrics']['unresolved_risk']}.")
    return "\n".join(lines)


def hide_names(text, case):
    """
    Swap real names for roles before text goes to the AI: the sender -> 'the Sender', the person it is about -> 'the Target',
    the student -> 'You', anyone else in the chat -> 'a classmate'. story.narrate() puts the names back on screen.
    """
    names = people(case)
    swaps = {names["sender"]: "the Sender", names["target"]: "the Target", names["you"]: "You"}
    for speaker, _ in split_messages(working_chat(case)):
        swaps.setdefault(speaker, "a classmate")
    for name in sorted(swaps, key=len, reverse=True):
        if name and name not in ("You", "the Sender", "the Target", "(unknown)") and len(name) > 1:
            text = re.sub(rf"\b{re.escape(name)}\b", swaps[name], text)
    return text


def summary_facts(case, summary):
    """
    Plain-text facts for the AI case summary.
    PRIVACY: roles only (the Sender, the Target, You). Real names are swapped out by hide_names().
    """
    result = case["analysis"].result
    signals = [CATEGORIES.get(s, s) for s in summary["signals"]] or ["no clear signs of harm"]
    lines = [f"Signs found: {', '.join(signals)}. {result.summary}",
             "People: the Sender (sender), the Target (the person it is about), You (the student).",
             f"If the message is forwarded it could reach {summary['saw_before']} of {summary['people']} people (risk {summary['risk_before']}/100); "
             f"with verify, report, tell an adult and support: {summary['saw_after']} people (risk {summary['risk_after']}/100)."]
    if summary["certainty"]:
        lines.append(f"The story's certainty went from {summary['certainty'][0]} to {summary['certainty'][1]} as it was retold"
                     + (" (an example, not something that happened)." if case.get("versions_hypothetical") else "."))
    for outcome in case.get("rewrites", []):
        if outcome.ok:
            lines.append(f"A kinder version was written: {outcome.result.rewrite}")
    return hide_names("\n".join(lines), case)
