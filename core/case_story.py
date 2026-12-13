"""
core/case_story.py - The thread that connects the six stages of a case. No drawing, no AI.

It answers: who is who in this chat, which message is the one to follow, how could a story be retold,
and what did the previous stage find (the "From the last stage" strip).
"""

import re

from core import ai_reading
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


def ai(case):
    """The AI's deep reading of the working chat, checked against the real messages (see core/ai_reading.py).
    Offline (or if the AI's numbers do not fit the chat) every value is empty and the word rules are used."""
    result = case["analysis"].result if case and case.get("analysis") else None
    return ai_reading.read(result, split_messages(working_chat(case)))


def main_sender(case, messages=None):
    """Who started the trouble: the AI's answer if it checks out, else the word rules' guess."""
    messages = messages if messages is not None else split_messages(working_chat(case))
    reading = ai(case)
    if reading["sender"] or reading["deep"]:
        return reading["sender"]
    return casekit.main_sender(messages)


def rumour_versions(case, messages):
    """The rumour and its retellings: chosen by the AI (live) or by word overlap (offline rules)."""
    reading = ai(case)
    if reading["rumour"] or reading["deep"]:
        return [messages[i][1] for i in reading["rumour"] if i < len(messages)]
    return casekit.extract_rumour_versions(messages)


def repair_lines(case, messages, limit=2):
    """(speaker, text) of messages worth rewriting kindly: the AI's choice (live) or the word rules (offline)."""
    reading = ai(case)
    if reading["repair"] or reading["deep"]:
        return [messages[i] for i in reading["repair"] if i < len(messages)][:limit]
    return casekit.messages_to_repair(messages, limit=limit)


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
    reading = ai(case)
    target = reading["target"] or target_person(messages)
    sender = reading["sender"] if reading["sender"] and reading["sender"] != target else sender_person(messages, target, viewer)
    return {"target": target, "sender": sender or "the Sender", "you": viewer or "You"}


def key_message(messages, case=None):
    """The message to follow through the stages: the student's own worrying message, else the rumour's first line,
    else the most hurtful, else the sad one, else the last."""
    mine = typed_concern(case) if case else None
    if mine:
        return mine["text"]
    if case:
        index = ai(case)["key"]
        if index is not None and index < len(messages):
            return messages[index][1]       # the AI chose it after reading the whole chat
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
    if len(rumour_versions(case, messages)) >= 3:
        return "rumour"
    signals = casekit.signals_from(case["analysis"].result) if case.get("analysis") else []
    if "emotional_distress" in signals and not repair_lines(case, messages, limit=1):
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
        settings, _ = casekit.ripple_settings_for(result, seed=int(case.get("seed", 7)))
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


def simulation_facts(names, key, action_label, extras_labels, metrics, rows):
    """Plain-text facts for the AI to explain. Every number here was made by the fixed simulation rules."""
    lines = [f"{names['sender']} posted \"{key}\" about {names['target']} in a class chat. {names['you']} is the student choosing what to do.",
             f"Choice: {action_label}." + (f" Also: {', '.join(extras_labels)}." if extras_labels else ""),
             f"Result: {metrics['people_who_saw_it']} of {metrics['people_in_network']} people saw it, {metrics['saw_changed_version']} saw a "
             f"changed version, unresolved risk {metrics['unresolved_risk']} out of 100. "
             f"{names['target']} {'saw it' if metrics['target_saw_it'] else 'did not see it'} and "
             f"{'was' if metrics['target_supported'] else 'was not'} supported."]
    lines += [f"Other choice '{r['label']}': {r['saw']} people saw it, risk {r['risk']}." for r in rows]
    return "\n".join(lines)


def summary_facts(case, summary):
    """Plain-text facts for the AI case summary."""
    names = people(case)
    result = case["analysis"].result
    signals = [CATEGORIES.get(s, s) for s in summary["signals"]] or ["no clear signs of harm"]
    lines = [f"Signs found: {', '.join(signals)}. {result.summary}",
             f"People: {names['sender']} (sender), {names['target']} (the person it is about), {names['you']} (the student).",
             f"If the message is forwarded it could reach {summary['saw_before']} of {summary['people']} people (risk {summary['risk_before']}/100); "
             f"with verify, report, tell an adult and support: {summary['saw_after']} people (risk {summary['risk_after']}/100)."]
    if summary["certainty"]:
        lines.append(f"The story's certainty went from {summary['certainty'][0]} to {summary['certainty'][1]} as it was retold"
                     + (" (an example, not something that happened)." if case.get("versions_hypothetical") else "."))
    for outcome in case.get("rewrites", []):
        if outcome.ok:
            lines.append(f"A kinder version was written: {outcome.result.rewrite}")
    return "\n".join(lines)
