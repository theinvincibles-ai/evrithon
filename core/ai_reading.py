"""
core/ai_reading.py - Checks the AI's deep reading of a chat BEFORE any stage uses it. Plain Python, no AI.

In live mode Gemini says things like "message 4 is the rumour", "Neil started it", "Arjun is the target".
The AI can make mistakes, so this file only lets a piece through if it fits the REAL chat:
  - every message number must exist in the chat
  - a message reading must name the same speaker as that message (otherwise ALL readings are ignored,
    because the numbers are probably shifted)
  - the sender must be someone who spoke in the chat; the target must be a speaker or a name written in the chat
If a piece fails a check (or we are offline), it is None / empty and the stage uses the word rules instead.
"""

import re

from core.schemas import SEVERITY

SEVERITY_ORDER = {name: rank for rank, name in enumerate(SEVERITY)}


def _same(a, b):
    return (a or "").strip().lower() == (b or "").strip().lower()


def _speaker(messages, name):
    """The speaker's name exactly as written in the chat, or None."""
    for speaker, _ in messages:
        if speaker != "(unknown)" and _same(speaker, name):
            return speaker
    return None


def _named_in_chat(messages, name):
    """A target who never spoke counts if their name is written in a message (e.g. 'don't add Arjun')."""
    if not name or len(name.strip()) < 2:
        return None
    speaker = _speaker(messages, name)
    if speaker:
        return speaker
    pattern = r"\b" + re.escape(name.strip()) + r"\b"
    return name.strip() if any(re.search(pattern, text, re.IGNORECASE) for _, text in messages) else None


def _index(messages, number):
    """1-based message number -> 0-based index, or None if it is not a real message."""
    try:
        number = int(number)
    except (TypeError, ValueError):
        return None
    return number - 1 if 1 <= number <= len(messages) else None


def readings_ok(analysis, messages):
    """True if the AI gave per-message readings AND every one matches the real chat (number and speaker)."""
    readings = getattr(analysis, "message_readings", None) or []
    if not readings:
        return False
    for reading in readings:
        index = _index(messages, reading.number)
        if index is None:
            return False
        if reading.speaker and not _same(reading.speaker, messages[index][0]):
            return False
    return True


def read(analysis, messages):
    """
    The checked AI reading as a plain dict (every value may be empty / None = 'use the rules'):
      deep                    True if the AI read every message and all numbers/speakers fit the chat
      sender, target          names that really appear in the chat
      key                     0-based index of the message to follow
      rumour                  0-based indexes: original then retellings (only if 2 or more)
      repair                  0-based indexes of messages worth rewriting
      per_message             {0-based index: [labels]} - only if ALL readings fit the chat
      severity                {category: worst severity the AI gave it}
      escalation              calming / steady / rising / mixed / unclear
    """
    empty = {"deep": False, "sender": None, "target": None, "key": None, "rumour": [], "repair": [], "per_message": {},
             "severity": {}, "escalation": "unclear"}
    if analysis is None or not messages:
        return empty
    out = dict(empty)
    people = getattr(analysis, "people", None)
    if people is not None:
        out["sender"] = _speaker(messages, people.main_sender)
        target = _named_in_chat(messages, people.target)
        out["target"] = target if target and not _same(target, out["sender"]) else None
    out["key"] = _index(messages, getattr(analysis, "key_message", 0))
    rumour = [_index(messages, n) for n in getattr(analysis, "rumour_messages", [])]
    rumour = [i for i in dict.fromkeys(rumour) if i is not None]
    out["rumour"] = rumour if len(rumour) >= 2 and rumour == sorted(rumour) else []
    repair = [_index(messages, n) for n in getattr(analysis, "repair_messages", [])]
    out["repair"] = [i for i in dict.fromkeys(repair) if i is not None]
    if readings_ok(analysis, messages):
        out["deep"] = True      # the AI read every message and its numbers fit: trust its choices, even 'none'
        per = {}
        for reading in analysis.message_readings:
            index = _index(messages, reading.number)
            per.setdefault(index, [])
            per[index] += [label for label in reading.labels if label not in per[index]]
        out["per_message"] = per
    for finding in getattr(analysis, "categories", []):
        if finding.severity and SEVERITY_ORDER[finding.severity] > SEVERITY_ORDER.get(out["severity"].get(finding.category, "none"), 0):
            out["severity"][finding.category] = finding.severity
    out["escalation"] = getattr(analysis, "escalation", "unclear") or "unclear"
    return out


def worst_severity(analysis, categories):
    """The most serious severity the AI gave to any of `categories` ('' if none was given)."""
    found = [f.severity for f in getattr(analysis, "categories", []) if f.category in categories and f.severity]
    return max(found, key=SEVERITY_ORDER.get) if found else ""
