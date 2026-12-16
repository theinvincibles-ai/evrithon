"""
safety/privacy.py - Finds and hides personal information BEFORE anything is sent to the AI.

We look for things like phone numbers, email addresses, links and long ID numbers
using "regular expressions" (patterns that match text). Anything we find is replaced
with a placeholder like [PHONE], so the AI never sees the real value.
"""

import re

# Each rule is: (what it is, the pattern that finds it)
PII_PATTERNS = [
    ("EMAIL", re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")),
    # Social media handles such as @riya_22 (emails were already hidden by the line above)
    ("HANDLE", re.compile(r"(?<![\w.@])@[A-Za-z0-9_.]{2,30}")),
    ("LINK", re.compile(r"(https?://\S+|www\.\S+)", re.IGNORECASE)),
    # Indian and international phone numbers: 10+ digits, maybe with +, spaces or dashes
    ("PHONE", re.compile(r"(?<!\w)(\+?\d[\d\s-]{8,}\d)(?!\w)")),
    # Words like "password: abc123" or "pin 4321"
    ("PASSWORD", re.compile(r"\b(password|passcode|pin|otp)\s*[:=is]*\s*\S+", re.IGNORECASE)),
    # Street addresses such as "12 MG Road" or "flat 4B"
    ("ADDRESS", re.compile(r"\b(\d+[A-Za-z]?\s+\w+\s+(road|rd|street|st|lane|nagar|marg|avenue|colony)|flat\s+\w+)\b", re.IGNORECASE)),
    # School / roll / admission ID numbers
    ("ID", re.compile(r"\b(roll|admission|student|school)\s*(no|number|id)?\.?\s*[:#]?\s*\d{3,}\b", re.IGNORECASE)),
]


def find_personal_info(text):
    """Return a list of the TYPES of personal info found (never the values themselves)."""
    found = []
    for label, pattern in PII_PATTERNS:
        if pattern.search(text or ""):
            found.append(label)
    return found


def redact(text):
    """Replace personal info with placeholders like [PHONE]. Returns the cleaned text."""
    cleaned = text or ""
    for label, pattern in PII_PATTERNS:
        cleaned = pattern.sub(f"[{label}]", cleaned)
    return cleaned


# ---------------- Hiding names from the AI (added 16 Dec) ----------------
# Before a chat goes to Gemini, each sender's name becomes "Person A", "Person B", ...
# (also where that name appears inside a message). When Gemini's answer comes back,
# we swap the real names back in, so the student still sees "Neil" and "Arjun".
# Gemini never sees the senders' names. Names that are only mentioned (never a sender) are not caught.

SPEAKER = re.compile(r"^\s*([A-Za-z][\w .'-]{0,20}):\s*\S", re.MULTILINE)
NOT_NAMES = {"system", "assistant", "user", "note", "context", "you", "me", "time", "date"}


def _label(number):
    letters = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    return "Person " + (letters[number] if number < 26 else str(number + 1))


def hide_names(text):
    """Returns (text with names swapped for 'Person A'..., mapping {'Person A': 'Neil', ...})."""
    names = []
    for match in SPEAKER.finditer(text or ""):
        name = match.group(1).strip()
        if name.lower() not in NOT_NAMES and name.lower() not in [n.lower() for n in names]:
            names.append(name)
    mapping = {}
    hidden = text or ""
    for number, name in sorted(enumerate(names), key=lambda pair: -len(pair[1])):   # longest names first
        label = _label(number)
        mapping[label] = name
        hidden = re.sub(r"(?<![\w])" + re.escape(name) + r"(?![\w])", label, hidden, flags=re.IGNORECASE)
    return hidden, mapping


def bring_back_names(value, mapping):
    """Put the real names back into the AI's answer (text, lists and dicts, all the way through)."""
    if not mapping:
        return value
    if isinstance(value, str):
        for label in sorted(mapping, key=len, reverse=True):     # "Person 27" before "Person 2"
            value = re.sub(re.escape(label) + r"(?![\w])", mapping[label], value, flags=re.IGNORECASE)
        return value
    if isinstance(value, list):
        return [bring_back_names(item, mapping) for item in value]
    if isinstance(value, dict):
        return {key: bring_back_names(item, mapping) for key, item in value.items()}
    return value


def hide_these_names(text, mapping):
    """Swap names we already know (from hide_names) for their labels in another piece of text."""
    for label, name in sorted(mapping.items(), key=lambda pair: -len(pair[1])):
        text = re.sub(r"(?<![\w])" + re.escape(name) + r"(?![\w])", label, text, flags=re.IGNORECASE)
    return text


def generate_without_names(provider, task, parts, schema, **options):
    """
    Ask the AI with every sender's name hidden, then put the names back in its answer.
    parts: list of (label, text). Senders are found in all the parts together.
    """
    _, mapping = hide_names("\n".join(text for _, text in parts))
    hidden_parts = [(label, hide_these_names(text, mapping)) for label, text in parts]
    result = provider.generate(task, hidden_parts, schema, **options)
    return type(result).model_validate(bring_back_names(result.model_dump(), mapping))
