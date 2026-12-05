"""Tests for core/case_story.py: who is who, the key message, retellings, and the stage-to-stage notes."""
import json
from pathlib import Path

from core import case as casekit
from core import case_story as story
from services.local_fallback import split_messages

DEMOS = json.loads((Path(__file__).resolve().parent.parent / "data" / "demo_cases.json").read_text())


def _case(demo):
    return {"conversation": demo["conversation"], "viewer": demo["viewer"], "other_side": demo["other_side"]}


def test_there_are_many_examples_and_several_have_rumours():
    assert len(DEMOS) >= 9
    rumours = [d for d in DEMOS if len(casekit.extract_rumour_versions(split_messages(d["conversation"]))) >= 3]
    assert len(rumours) >= 4


def test_everyone_found_is_really_in_the_chat():
    for demo in DEMOS:
        names = story.people(_case(demo))
        speakers = {s for s, _ in split_messages(demo["conversation"])}
        assert names["sender"] in speakers, demo["name"]
        assert names["target"] != names["sender"], demo["name"]
        assert names["target"] != "the Target", demo["name"]


def test_sender_is_not_the_viewer():
    for demo in DEMOS:
        assert story.people(_case(demo))["sender"] != demo["viewer"], demo["name"]


def test_hypothetical_retellings_are_stable_and_quote_the_original():
    one = story.hypothetical_retellings("you're so useless", "Dev", "Sam")
    assert one == story.hypothetical_retellings("you're so useless", "Dev", "Sam")
    assert len(one) == 3 and one[0] == "you're so useless" and "you're so useless" in one[2]
    assert "everyone knows" in one[2].lower() and "Send this to everyone" in one[2]


def test_evolve_mode_per_example():
    modes = {}
    from engines.context_analyzer import analyse
    for demo in DEMOS:
        c = _case(demo)
        c["analysis"] = analyse(demo["conversation"], demo["context"], None)
        modes[demo["name"]] = story.evolve_mode(c)
    assert modes["The Trip Group"] == "rumour" and modes["The Locker Rumour"] == "rumour"
    assert modes["The Quiet Classmate"] == "support"
    assert modes["The Game Chat"] == "retold"


def test_narrate_puts_real_names_in():
    out = story.narrate("The Sender posts the message. It reaches You. The targeted person sees it.",
                        {"sender": "Neil", "target": "Arjun", "you": "Isha"})
    assert "Neil (the Sender)" in out and "Isha (you)" in out


def test_chain_notes_mention_the_cases_own_message():
    from engines.context_analyzer import analyse
    demo = DEMOS[0]
    c = _case(demo)
    c["analysis"] = analyse(demo["conversation"], demo["context"], None)
    for step in (1, 2, 3, 4, 5):
        assert story.chain_note(c, step)
    assert "Neil" in story.chain_note(c, 1) and "Arjun" in story.chain_note(c, 1)


def test_two_sides_come_from_the_chat():
    a_name, a_acc, b_name, b_acc = story.two_sides(_case(DEMOS[0]))
    assert a_name == "Neil" and "Neil" in a_acc and b_name == "Arjun" and b_acc
