"""
core/message_model.py - Turns a chat into a "view-model" that a phone screen can draw.

The view-model is plain Python data (lists and dicts). There is NO drawing and NO AI here, so it is easy to test.

It answers these questions about a chat:
  - Who is in it, and what colour is each person's avatar?          (participants)
  - Whose messages are blue "outgoing" ones? (the "View as" person)  (viewer)
  - Which messages are grouped together?                              (first_in_run / last_in_run)
  - What time label does each message show?                           (time_label)
  - Which messages did Evrithon's analysis point at, and why?         (annotations)

TWO IMPORTANT HONESTY RULES
  1. Times are ILLUSTRATIVE unless the chat line really contains a time like "[4:12 PM] Neil: hello".
     Illustrative times only make the phone look real. They are never used as evidence in any analysis or report.
  2. Choosing a different "View as" person changes ONLY which bubbles are blue. It never changes the
     messages or the annotations (those depend only on the text and on the analysis).
"""

import hashlib
import re

from core import ai_reading
from services.local_fallback import RULES, split_messages

# Colours for avatars (picked from the person's name, so each person keeps the same colour every time)
AVATAR_COLOURS = ["#5e5ce6", "#ff9f0a", "#30b0c7", "#ff6482", "#34c759", "#bf5af2", "#64d2ff", "#ac8e68"]

# The label, symbol and "kind" (risk / uncertain / support) for each type of annotation.
# The symbol is shown together with the words, so colour is never the only clue.
ANNOTATION_INFO = {
    "potentially_hurtful": ("Possibly hurtful", "▲", "risk"),
    "harassment_or_threat": ("Possible threat or harassment", "▲", "risk"),
    "social_exclusion": ("Possible exclusion", "✕", "risk"),
    "manipulation": ("Pressure or manipulation", "◆", "uncertain"),
    "unverified_rumour": ("Unverified claim", "?", "uncertain"),
    "pressure_to_share": ("Pressure to share", "↗", "uncertain"),
    "emotional_distress": ("Possible distress", "●", "uncertain"),
    "harmless_or_supportive": ("Supportive", "♥", "support"),
}

# Phrases that mean "pass this on" (used to add the 'Pressure to share' label to a rumour message)
SHARE_PATTERNS = [r"\bforward (this|it|to)\b", r"\bshare (this|it|now)\b", r"\bspread the word\b",
                  r"\bsend (this|it) to\b", r"\bbefore it'?s? (gets )?deleted\b"]

# Phrases that really show support (a plain "lol" or "haha" does NOT count as support)
SUPPORT_PATTERNS = [r"\bi care\b", r"\bhere for you\b", r"\bare you (ok|okay|alright)\b", r"\bproud of you\b",
                    r"\bwant to talk\b", r"\bcongrats\b", r"\bwell done\b", r"\bgreat job\b", r"\byou can do it\b",
                    r"\bthank(s| you)\b", r"\bwhy are we leaving\b", r"\bthat wasn'?t (ok|okay|cool)\b",
                    r"\bare you alright\b"]

# Illustrative gaps (minutes) between messages. Fixed list so the same chat always gets the same times.
ILLUSTRATIVE_GAPS = [0, 1, 1, 2, 1, 3, 1, 2, 4, 1, 2, 1]
ILLUSTRATIVE_START = 16 * 60 + 12   # 4:12 PM, in minutes after midnight

TIME_PREFIX = re.compile(r"^\s*\[(\d{1,2}):(\d{2})\s*([AaPp][Mm])?\]\s*(.*)$")


# ---------------------------------------------------------------- small helpers

def initials(name):
    """Two-letter avatar text, e.g. 'Arjun' -> 'A', 'Class Trip' -> 'CT'."""
    words = [w for w in re.findall(r"[A-Za-z0-9]+", name or "")]
    if not words:
        return "?"
    if len(words) == 1:
        return words[0][0].upper()
    return (words[0][0] + words[1][0]).upper()


def avatar_colour(name):
    digest = hashlib.sha256((name or "").encode("utf-8")).digest()
    return AVATAR_COLOURS[digest[0] % len(AVATAR_COLOURS)]


def format_time(minutes):
    """Minutes after midnight -> '4:12 PM'."""
    minutes = minutes % (24 * 60)
    hour, minute = divmod(minutes, 60)
    suffix = "AM" if hour < 12 else "PM"
    hour12 = hour % 12 or 12
    return f"{hour12}:{minute:02d} {suffix}"


def parse_real_time(prefix_match):
    """Turn the pieces of a '[4:12 PM]' prefix into a display label like '4:12 PM'."""
    hour, minute, ampm = int(prefix_match.group(1)), int(prefix_match.group(2)), prefix_match.group(3)
    if minute > 59 or hour > 23:
        return None
    if ampm:
        if not 1 <= hour <= 12:
            return None
        return f"{hour}:{minute:02d} {ampm.upper()}"
    return format_time(hour * 60 + minute)


def parse_conversation(raw_text):
    """
    Split raw chat text into messages. Each message is a dict with speaker, text and an optional REAL time label.
    A line may start with a real time, like:  [4:12 PM] Neil: hello
    Lines without a time get time = None (the illustrative time is added later).
    Speaker/text are exactly what split_messages() finds, so Classic and New UI always agree.
    """
    cleaned_lines, real_times = [], []
    for line in (raw_text or "").splitlines():
        if not line.strip():
            continue
        match = TIME_PREFIX.match(line)
        if match and parse_real_time(match):
            real_times.append(parse_real_time(match))
            cleaned_lines.append(match.group(4))
        else:
            real_times.append(None)
            cleaned_lines.append(line)
    pairs = split_messages("\n".join(cleaned_lines))
    return [{"speaker": speaker, "text": text, "real_time": real_times[i] if i < len(real_times) else None}
            for i, (speaker, text) in enumerate(pairs)]


def default_viewer(messages, preferred=None, main_sender=None):
    """
    Who is "View as" by default? Order of choice:
      1. the preferred name (from the demo case), if that person is in the chat
      2. the last speaker who is not the main sender of hurtful messages (the bystander)
      3. the last speaker
    """
    speakers = []
    for message in messages:
        if message["speaker"] not in speakers and message["speaker"] != "(unknown)":
            speakers.append(message["speaker"])
    if preferred and preferred in speakers:
        return preferred
    for message in reversed(messages):
        if message["speaker"] not in ("(unknown)", main_sender):
            return message["speaker"]
    return speakers[-1] if speakers else None


# ---------------------------------------------------------------- annotations

def _normalise(text):
    return re.sub(r"\s+", " ", (text or "").lower()).strip()


def _strip_speaker(quote):
    """Evidence from offline rules looks like 'Neil: don't add Arjun'. Remove the 'Neil: ' part."""
    return re.sub(r"^[A-Za-z][\w .'-]{0,20}:\s*", "", quote or "")


def _evidence_matches(evidence, message_text):
    quote, text = _normalise(_strip_speaker(evidence)), _normalise(message_text)
    if len(quote) < 4 or not text:
        return False
    return quote in text or text in quote


def annotate(messages, analysis, source_label="analysis", simulated_positions=None):
    """
    Work out which messages carry which annotations. Returns a list (one entry per message) of lists of dicts:
      {"key", "label", "symbol", "kind", "source"}
    LIVE AI with a deep reading: the chips come ONLY from the AI's reading of each message in the context of the
    whole chat (no word rules), so a joke between friends is not flagged just because of one rude-sounding word.
    Otherwise two sources, both shown honestly:
      "analysis": the message contains a quote the analysis gave as evidence (AI or offline rules)
      "rules":    Evrithon's fixed word-pattern check found the same kind of pattern in the message
    simulated_positions: positions of pretend-classmate replies (the AI never read those, so they get no AI chips).
    Annotations never depend on who the viewer is.
    """
    result = [[] for _ in messages]
    simulated_positions = set(simulated_positions or [])
    real_positions = [i for i in range(len(messages)) if i not in simulated_positions]
    reading = ai_reading.read(analysis, [(messages[i]["speaker"], messages[i]["text"]) for i in real_positions])
    if reading["deep"]:
        for working_index, labels in reading["per_message"].items():
            position = real_positions[working_index]
            for key in labels:
                if key in ANNOTATION_INFO and not any(item["key"] == key for item in result[position]):
                    label, symbol, kind = ANNOTATION_INFO[key]
                    result[position].append({"key": key, "label": label, "symbol": symbol, "kind": kind, "source": "ai_reading"})
        return result

    def add(index, key, source):
        if any(item["key"] == key for item in result[index]):
            return
        label, symbol, kind = ANNOTATION_INFO[key]
        result[index].append({"key": key, "label": label, "symbol": symbol, "kind": kind, "source": source})

    def is_supportive(text):
        return any(re.search(p, text, re.IGNORECASE) for p in SUPPORT_PATTERNS)

    # 1. From the analysis evidence
    if analysis is not None:
        for finding in analysis.categories:
            if finding.category not in ANNOTATION_INFO or not finding.evidence:
                continue
            for index, message in enumerate(messages):
                if not _evidence_matches(finding.evidence, message["text"]):
                    continue
                # "Supportive" must really read as support (the analysis may quote a friendly 'lol')
                if finding.category == "harmless_or_supportive" and not is_supportive(message["text"]):
                    continue
                add(index, finding.category, source_label)

    # 2. From the fixed rule patterns (labelled as "rules")
    for index, message in enumerate(messages):
        for category, patterns in RULES.items():
            if category not in ANNOTATION_INFO or category == "harmless_or_supportive":
                continue
            if any(re.search(p, message["text"], re.IGNORECASE) for p in patterns):
                add(index, category, "rules")
        if any(re.search(p, message["text"], re.IGNORECASE) for p in SHARE_PATTERNS):
            add(index, "pressure_to_share", "rules")
        if is_supportive(message["text"]):
            add(index, "harmless_or_supportive", "rules")
    return result


# ---------------------------------------------------------------- the view-model

def build_chat_model(raw_text, analysis=None, viewer=None, group_name="", preferred_viewer=None,
                     main_sender=None, selected=None, simulated=None, extra_findings=None):
    """
    Build everything the phone needs. `viewer` is the "View as" person (None = default viewer).
    Returns a dict:
      group_name, participants [{name, initials, colour, is_viewer}], viewer, times_illustrative (bool),
      messages [{index, speaker, text, outgoing, show_sender, show_avatar, first_in_run, last_in_run,
                 time_label, time_is_illustrative, annotations, selected}]
    """
    parsed = parse_conversation(raw_text)
    viewer = viewer if viewer and any(m["speaker"] == viewer for m in parsed) else \
        default_viewer(parsed, preferred_viewer, main_sender)

    names = []
    for message in parsed:
        if message["speaker"] not in names and message["speaker"] != "(unknown)":
            names.append(message["speaker"])
    participants = [{"name": n, "initials": initials(n), "colour": avatar_colour(n), "is_viewer": n == viewer}
                    for n in names]
    is_group = len(names) > 2
    title = group_name or (", ".join(names[:3]) if is_group else next((n for n in names if n != viewer), "Messages"))

    annotations = annotate(parsed, analysis, simulated_positions=(simulated or {}).keys())
    # Extra findings read from ONE typed message on its own (live practice chat), shown as 'analysis' chips
    for position, keys in (extra_findings or {}).items():
        if 0 <= position < len(annotations):
            for key in keys:
                if key in ANNOTATION_INFO and key != "harmless_or_supportive" \
                        and not any(a["key"] == key for a in annotations[position]):
                    label, symbol, kind = ANNOTATION_INFO[key]
                    annotations[position].append({"key": key, "label": label, "symbol": symbol, "kind": kind,
                                                  "source": "analysis"})
    messages, clock = [], ILLUSTRATIVE_START
    for index, message in enumerate(parsed):
        clock += ILLUSTRATIVE_GAPS[index % len(ILLUSTRATIVE_GAPS)]
        speaker = message["speaker"]
        previous = parsed[index - 1]["speaker"] if index > 0 else None
        following = parsed[index + 1]["speaker"] if index + 1 < len(parsed) else None
        outgoing = speaker == viewer
        first_in_run, last_in_run = speaker != previous, speaker != following
        real = message["real_time"]
        messages.append({
            "index": index, "speaker": speaker, "text": message["text"], "outgoing": outgoing,
            "show_sender": is_group and not outgoing and first_in_run and speaker != "(unknown)",
            "show_avatar": is_group and not outgoing and last_in_run and speaker != "(unknown)",
            "first_in_run": first_in_run, "last_in_run": last_in_run,
            "time_label": real or format_time(clock), "time_is_illustrative": real is None,
            "annotations": annotations[index], "selected": selected == index, "simulated": (simulated or {}).get(index, ""),
        })
    return {"group_name": title, "is_group": is_group, "participants": participants, "viewer": viewer,
            "times_illustrative": any(m["time_is_illustrative"] for m in messages), "messages": messages}


def message_findings(model, index):
    """The annotations of one message, as short plain sentences (used by 'Look closer at a message')."""
    if index is None or not 0 <= index < len(model["messages"]):
        return []
    sources = {"analysis": "found in the analysis evidence", "rules": "found by Evrithon's fixed word-pattern check",
               "ai_reading": "the AI's reading of this message in the context of the whole chat"}
    return [f"{a['symbol']} {a['label']} ({sources.get(a['source'], a['source'])})" for a in model["messages"][index]["annotations"]]
