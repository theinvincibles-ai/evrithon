"""
services/local_fallback.py - OFFLINE mode: simple rules that work with no internet and no AI.

These rules are much less clever than Gemini. They look for word patterns.
Everything they produce is labelled "Offline rules" in the app, so nobody
mistakes it for real AI analysis.
"""

import re

from core.schemas import CategoryFinding, ContextAnalysis, PerspectiveResult, RewriteResult
from safety.escalation import check_escalation

# Word patterns for each category. (Short lists on purpose - easy to read and change.)
RULES = {
    "harassment_or_threat": [r"\bi('ll| will) (hurt|beat|kill|get) you\b", r"\bwatch your back\b", r"\byou('re| are) dead\b",
                             r"\bshut up\b", r"\bmar ja(a)?\b", r"\bchup (kar|reh)\b", r"\bnobody wants you\b", r"\bkill yourself\b", r"\bkys\b"],
    "potentially_hurtful": [r"\b(stupid|idiot|loser|ugly|fat|dumb|weirdo|freak|pathetic|useless|cringe)\b",
                            r"\bno one likes you\b", r"\blol (look at|what a)\b", r"\bi hate you\b", r"\byou suck\b",
                            r"\byou('re| are) (so |such a |really )?(annoying|gross|trash|garbage|worthless|a joke|disgusting)\b",
                            r"\bnobody likes you\b", r"\b(bewakoof|pagal|nalla|chhapri|ghatiya|bekaar|kamina|kamine|gadha)\b",
                            r"\btujhe koi pasand nahi\b", r"\bkoi tujhse baat nahi\b", r"\bgo away\b", r"\bget lost\b", r"\binsult(s|ing)? (you|him|her|them)\b",
                            r"\bi('ll| will) (ruin|destroy|embarrass|humiliate) (you|him|her|them)\b",
                            # Added 16 Dec from the audit's practice chats (NOT from the held-out test set):
                            r"\b(he|she|they)('s| is| are|'re) (so |such an? |really |literally )?(annoying|gross|weird|cringe|a joke|trash|a clown)\b",
                            r"\b(clown|faltu)\b", r"🤡", r"\bgo cry\b", r"\bsaid no one ever\b", r"\btera kuch nahi ho sakta\b"],
    "social_exclusion": [r"\b(don'?t|do not|dont) (invite|add|let) (him|her|them|\w+)\b", r"\bnot invited\b",
                         r"\b(remove|kick) (him|her|them|\w+) (from|out)\b", r"\bleave (him|her|them) out\b",
                         r"\bnew group without\b", r"\b(isko|usko|usse) (nahi bulana|mat bulao|group (se|mein) nikalo)\b", r"\bgroup mein mat (add|daalo|dalo)\b", r"\byou can'?t sit with us\b", r"\bno space for you\b",
                         r"\b(new |separate |another )?(gc|group chat|group) without\b", r"\bdon'?t sit with\b",
                         r"\bkoi (isse|usse|isko|usko) baat (mat|nahi)\b"],
    "unverified_rumour": [r"\bi heard\b", r"\bpeople are saying\b", r"\bapparently\b", r"\bsomeone (said|told)\b", r"\bsuna hai\b", r"\bsab keh rahe\b", r"\bsabko bata do\b",
                          r"\bforward (this|to)\b", r"\b(everyone|everybody|people|they) (is|are|'re) saying\b", r"\bspread the word\b", r"\b(everyone|everybody) knows\b", r"\brumou?r\b"],
    "manipulation": [r"\bif you (were|are) (really )?my friend\b", r"\bdon'?t tell anyone\b", r"\bkisi ko (mat|nahi) bata(na|o)?\b", r"\byou owe me\b",
                     r"\bor else\b", r"\bprove (it|you)\b", r"\beveryone else (is|has)\b", r"\bour secret\b"],
    "emotional_distress": [r"\bno one (likes|cares about) me\b", r"\bi hate myself\b", r"\bso alone\b", r"\bcan'?t take\b",
                           r"\beveryone hates me\b", r"\b(worthless|hopeless)\b", r"\bwant to disappear\b", r"\bcrying\b"],
    "harmless_or_supportive": [r"\b(thanks|thank you|congrats|well done|great job|proud of you|you can do it)\b",
                               r"\b(haha|lol|😂|🤣)\b", r"\bare you ok(ay)?\b", r"\bhere for you\b", r"\bsee you\b"],
}
NEGATIVE = ["harassment_or_threat", "potentially_hurtful", "social_exclusion", "manipulation"]


def split_messages(text):
    """Split a conversation into (speaker, message) pairs. Lines like 'Riya: hello'."""
    pairs = []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        match = re.match(r"^([A-Za-z][\w .'-]{0,20}):\s*(.+)$", line)
        if match:
            pairs.append((match.group(1).strip(), match.group(2).strip()))
        else:
            pairs.append(("(unknown)", line))
    return pairs


def find_evidence(text, patterns):
    """Return the short line of text where the first pattern matches, or '' if none."""
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            line_start = text.rfind("\n", 0, match.start()) + 1
            line_end = text.find("\n", match.end())
            line = text[line_start: line_end if line_end != -1 else len(text)].strip()
            return line[:160]
    return ""


def offline_context_analysis(conversation, context=""):
    messages = split_messages(conversation)
    findings = []
    negative_lines_by_speaker = {}

    for category, patterns in RULES.items():
        evidence = find_evidence(conversation, patterns)
        if evidence:
            findings.append(CategoryFinding(category=category, confidence="low", evidence=evidence,
                                            reason="Matched a word pattern (offline rules cannot understand tone or sarcasm)."))

    # Repetition: only if the SAME speaker sent 2 or more negative messages (that is evidence).
    for speaker, message in messages:
        if any(re.search(p, message, re.IGNORECASE) for c in NEGATIVE for p in RULES[c]):
            negative_lines_by_speaker[speaker] = negative_lines_by_speaker.get(speaker, 0) + 1
    repeated = {s: n for s, n in negative_lines_by_speaker.items() if n >= 2 and s != "(unknown)"}
    if repeated:
        who = ", ".join(f"{s} ({n} messages)" for s, n in repeated.items())
        findings.append(CategoryFinding(category="repeated_targeting", confidence="low",
                                        evidence=who, reason="The same sender wrote several negative messages in this text."))

    negative_found = [f for f in findings if f.category in NEGATIVE]
    escalation = check_escalation(conversation)

    if escalation["level"] == "urgent" or any(f.category == "harassment_or_threat" for f in findings):
        level = "serious"
    elif negative_found or any(f.category in ("unverified_rumour", "emotional_distress") for f in findings):
        level = "concerning"
    elif findings:
        level = "okay"
    else:
        level = "unclear"
        findings.append(CategoryFinding(category="unclear_context", confidence="low", evidence="",
                                        reason="No known patterns matched. The meaning depends on context."))

    steps = ["Pause before replying or forwarding anything."]
    if negative_found:
        steps += ["If it is hurtful, don't reply in anger - save a screenshot and use the app's report/block tools.",
                  "Check in privately with the person who was targeted."]
    if any(f.category == "unverified_rumour" for f in findings):
        steps.append("Don't forward claims you can't check. Ask: who said this first, and how do they know?")
    if any(f.category == "emotional_distress" for f in findings) or escalation["level"] != "none":
        steps.append("Talk to a trusted adult - a parent, teacher or school counsellor.")
    if level == "okay":
        steps = ["This looks friendly. Keep being kind!"]

    return ContextAnalysis(
        summary=f"Offline rule check of {len(messages)} message(s). Rules only look for word patterns, so treat this as a rough guide.",
        overall_level=level,
        categories=findings,
        observed_facts=[f"There are {len(messages)} message(s) from {len({s for s, _ in messages})} sender(s)."],
        assumptions_to_avoid=["Don't assume anyone's intentions or feelings from words alone.",
                              "One unkind message does not make someone 'a bully'."],
        missing_context=["Tone of voice and whether people were joking", "What happened before these messages",
                         "The relationship between the people"] + ([context and "Context given: " + context[:120]] if context else []),
        uncertainty="High. Offline rules cannot understand sarcasm, slang, jokes between friends or the wider situation.",
        possible_impact="Hurtful or excluding messages can make someone feel unsafe or alone." if negative_found
        else "No clear harm detected by the offline rules.",
        next_steps=steps,
        trusted_adult_suggested=level == "serious" or escalation["level"] != "none",
    )


# ---------------- Empathy & Repair (offline) ----------------

# Whole phrases first: these are rewritten as a feeling instead of a judgement about a person.
SOFTER_PHRASES = {
    r"\b(he|she|they)('s| is| are|'re) (so |really )?annoying\b": "I'm finding this a bit frustrating",
    r"\b(nobody|no one) likes you\b": "I'm upset with you right now",
    r"\byou('re| are) (so |such an? )?(idiot|loser)\b": "I don't agree with you",
}

SOFTER_WORDS = {
    r"\bstupid\b": "not well thought out", r"\bidiot\b": "", r"\bdumb\b": "confusing", r"\bloser\b": "",
    r"\bshut up\b": "please let me finish", r"\bcringe\b": "not my style", r"\bugly\b": "", r"\bweirdo\b": "",
    r"\bhate\b": "don't like", r"\bworst\b": "not great", r"\buseless\b": "not helpful", r"\bnobody cares\b": "I'm not sure about this",
}


def offline_rewrite(message):
    text = message
    changes = []
    for pattern, replacement in SOFTER_PHRASES.items():
        found = re.search(pattern, text, re.IGNORECASE)
        if found:
            text = re.sub(pattern, replacement, text, flags=re.IGNORECASE)
            changes.append(f'Replaced "{found.group(0)}" with "{replacement}" (a feeling, not a label)')
    for pattern, replacement in SOFTER_WORDS.items():
        if re.search(pattern, text, re.IGNORECASE):
            word = re.search(pattern, text, re.IGNORECASE).group(0)
            text = re.sub(pattern, replacement, text, flags=re.IGNORECASE)
            changes.append(f'Replaced "{word}"' + (f' with "{replacement}"' if replacement else " (removed)"))
    if text.isupper() and len(text) > 5:
        text = text.capitalize()
        changes.append("Changed ALL CAPS (which reads like shouting) to normal case")
    if re.search(r"!{2,}", text):
        text = re.sub(r"!{2,}", "!", text)
        changes.append("Reduced repeated exclamation marks")
    text = re.sub(r"\s{2,}", " ", text).strip(" ,")
    if changes and not text.lower().startswith("i"):
        text = "I feel upset about this. " + text
        changes.append('Started with an "I feel" sentence, which explains your feelings without attacking')
    return RewriteResult(
        rewrite=text,
        intent_kept="The offline rules keep your sentence and only soften known hurtful words.",
        what_changed=changes or ["No known hurtful words were found. The offline rules made no changes."],
        why_it_helps="Talking about the problem (not the person) makes it easier for the other person to listen.",
    )


def offline_perspective(situation):
    return PerspectiveResult(
        questions=[
            "If you were the person receiving this message, what might you think first?",
            "Who else might see this message, and how might it look to them?",
            "What might have happened before this message that you don't know about?",
            "Will this matter in a week? What would you want people to remember about how you acted?",
            "What is one kind or fair thing you could do next?",
        ],
        possible_feelings=["hurt", "embarrassed", "confused", "left out", "angry", "worried"],
        reminder="These are general questions from the offline question bank. We can't know how a real person feels.",
    )
