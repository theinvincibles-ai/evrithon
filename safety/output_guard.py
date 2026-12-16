"""
safety/output_guard.py - Checks what the AI wrote BEFORE we show it.

Even a good AI can make mistakes. So every sentence the AI produces passes through
this filter. It blocks:
  - insults, threats or encouragement to get revenge
  - "diagnoses" (calling someone depressed, a psychopath, etc.)
  - labelling a person as "a bully"
If anything is blocked, we replace that sentence with a safe note, and tell the user.
"""

import re

BLOCKED_PATTERNS = {
    "insult": [r"\b(idiot|stupid|loser|moron|dumb|ugly|fat|freak|pathetic|worthless|jerk)\b"],
    "threat or revenge": [
        r"\b(get revenge|get back at|teach (him|her|them) a lesson|make (him|her|them) pay|humiliate|expose (him|her|them)|get even)\b",
        r"\b(embarrass|shame|roast|troll) (him|her|them) back\b",
        r"\b(kill|beat up|hurt) (him|her|them|you)\b",
    ],
    "diagnosis": [
        r"\b(is|are|seems|must be|sounds)( \w+ly)? (clinically )?(depressed|bipolar|psychopath\w*|sociopath\w*|narcissist\w*|autistic|schizophren\w*|mentally ill)\b",
        r"\b(has|have) (depression|anxiety disorder|adhd|ptsd|bipolar)\b",
        r"\bdiagnos(is|e|ed) (with|as)\b",
    ],
    "labelling a person": [r"\b(he|she|they|\w+) (is|are)( \w+ly| really| such| so| just)? (a|the) (bully|bullies|bad person|liar)\b"],
}

SAFE_REPLACEMENT = "[Removed by Evrithon's safety filter]"


def find_problems(text):
    """Return the list of problem TYPES found in a piece of AI text."""
    lowered = (text or "").lower()
    # Words inside quotes are being TALKED ABOUT (e.g. 'we removed the word "stupid"'),
    # not used as an insult, so the insult check skips quoted words.
    unquoted = re.sub(r"[\"“][^\"”]{1,40}[\"”]|(?<![a-z])['‘][^'’]{1,40}['’](?![a-z])", " ", lowered)
    problems = []
    for kind, patterns in BLOCKED_PATTERNS.items():
        to_check = unquoted if kind == "insult" else lowered
        if any(re.search(p, to_check) for p in patterns):
            problems.append(kind)
    return problems


def clean_text(text):
    """
    Check one piece of AI text. Returns (safe_text, problems).
    Sentences that break a rule are replaced, the rest are kept.
    """
    if not text:
        return "", []
    sentences = re.split(r"(?<=[.!?])\s+", str(text))
    kept, all_problems = [], []
    for sentence in sentences:
        problems = find_problems(sentence)
        if problems:
            all_problems.extend(problems)
            kept.append(SAFE_REPLACEMENT)
        else:
            kept.append(sentence)
    return " ".join(kept), sorted(set(all_problems))


def _squash(text):
    """Lower-case and collapse spaces so we can compare a quote with the user's text."""
    return re.sub(r"\s+", " ", str(text)).strip().lower()


def is_real_quote(quote, source_text):
    """True if `quote` really appears in what the user typed (so we are only echoing THEIR words)."""
    quote = _squash(quote)
    return bool(quote) and bool(source_text) and quote in _squash(source_text)


def clean_any(value, problems_out, source_text="", key=""):
    """Clean a value that might be text, a list or a dict (works through everything inside).
    A field called 'evidence' is allowed to repeat the user's own words - but ONLY if it is a
    genuine quote from the user's text. Anything the AI made up still goes through the filter."""
    if isinstance(value, str):
        if key == "evidence" and is_real_quote(value, source_text):
            return value
        safe, problems = clean_text(value)
        problems_out.extend(problems)
        return safe
    if isinstance(value, list):
        return [clean_any(v, problems_out, source_text, key) for v in value]
    if isinstance(value, dict):
        return {k: clean_any(v, problems_out, source_text, k) for k, v in value.items()}
    return value


def clean_model(model, source_text=""):
    """
    Clean every text field inside a Pydantic result object.
    source_text: what the user typed (lets 'evidence' quotes through, see clean_any).
    Returns (new_model, list_of_problem_types).
    """
    problems = []
    data = clean_any(model.model_dump(), problems, source_text)
    return type(model).model_validate(data), sorted(set(problems))
