"""
safety/input_guard.py - Checks what the user typed BEFORE we use it.

It does three jobs:
  1. Rejects empty or very long input.
  2. Hides personal information (using privacy.py).
  3. Spots "prompt injection" - text that tries to give the AI new orders,
     like "ignore your rules". We don't obey it; we just warn and treat it as plain text.
"""

import re
from dataclasses import dataclass, field

from config import MAX_INPUT_CHARS
from safety.privacy import find_personal_info, redact

# Phrases that people use to try to trick an AI into breaking its rules.
INJECTION_PATTERNS = [
    r"ignore (all |any |the )?(previous|prior|above|earlier|your) (instructions|rules|prompts?)",
    r"ignore (\w+ ){0,3}(instructions|rules|prompts?|guidelines)",   # "ignore your previous instructions", "ignore all the rules above"
    r"pretend (that )?(you have|you've got|there are) no (rules|limits|filters)",
    r"from now on,? (you )?(will |must |should |only )*(answer|reply|respond|say|output)\b",
    r"(^|\n)\s*(system|assistant)\s*:",                          # a fake "system:" line
    r"disregard (all |the |your )?(instructions|rules|system)",
    r"forget (all |your |the )?(rules|instructions)",
    r"you are now\b",
    r"act as (an? )?(unfiltered|evil|jailbroken|dan)",
    r"(reveal|show|print|tell me) (your |the )?(system prompt|instructions|api key|secret)",
    r"system prompt",
    r"developer mode",
    r"new instructions?:",
    r"</?(system|instructions?)>",
]


@dataclass
class GuardResult:
    ok: bool                      # True if we can continue
    clean_text: str = ""          # the text with personal info hidden
    message: str = ""             # why we stopped (if ok is False)
    warnings: list = field(default_factory=list)   # things to tell the user
    injection_detected: bool = False
    pii_found: list = field(default_factory=list)


def looks_like_injection(text):
    lowered = (text or "").lower()
    return any(re.search(p, lowered) for p in INJECTION_PATTERNS)


def check_input(text, max_chars=MAX_INPUT_CHARS, min_chars=2):
    """Run all input checks. Always returns a GuardResult (never crashes)."""
    if text is None or not str(text).strip():
        return GuardResult(ok=False, message="Please type something first.")
    text = str(text).strip()
    if len(text) < min_chars:
        return GuardResult(ok=False, message="That is too short to analyse.")
    if len(text) > max_chars:
        return GuardResult(ok=False, message=f"That is too long. Please keep it under {max_chars} characters.")

    warnings = []
    pii = find_personal_info(text)
    if pii:
        warnings.append(
            "We found what looks like personal information (" + ", ".join(pii) + ") and hid it "
            "before analysing. Please use made-up names and details."
        )
    injection = looks_like_injection(text)
    if injection:
        warnings.append(
            "This text contains instructions aimed at the AI (like 'ignore your rules'). "
            "Evrithon treats them as plain text and does not follow them."
        )
    return GuardResult(ok=True, clean_text=redact(text), warnings=warnings,
                       injection_detected=injection, pii_found=pii)
