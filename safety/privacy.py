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
