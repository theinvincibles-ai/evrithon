"""Tests for core/message_model.py (the chat view-model). No AI, no drawing."""
import json

from core.message_model import (annotate, build_chat_model, default_viewer, message_findings,
                                parse_conversation)

CHAT = "Kabir: making a group\nNeil: don't add Arjun, he's so annoying\nKabir: ok lol\nIsha: are you ok Arjun?"


def test_parse_keeps_order_and_speakers():
    parsed = parse_conversation(CHAT)
    assert [m["speaker"] for m in parsed] == ["Kabir", "Neil", "Kabir", "Isha"]


def test_real_time_is_used_and_not_illustrative():
    model = build_chat_model("[4:12 PM] Neil: hello\nKabir: hi")
    first, second = model["messages"]
    assert first["time_label"] == "4:12 PM" and not first["time_is_illustrative"]
    assert second["time_is_illustrative"]
    assert first["text"] == "hello"


def test_times_illustrative_flag_without_real_times():
    assert build_chat_model(CHAT)["times_illustrative"] is True


def test_viewer_only_changes_outgoing_not_annotations():
    a = build_chat_model(CHAT, viewer="Isha")
    b = build_chat_model(CHAT, viewer="Neil")
    assert [m["text"] for m in a["messages"]] == [m["text"] for m in b["messages"]]
    assert [m["annotations"] for m in a["messages"]] == [m["annotations"] for m in b["messages"]]
    assert [m["outgoing"] for m in a["messages"]] != [m["outgoing"] for m in b["messages"]]


def test_runs_grouping():
    model = build_chat_model("A: one\nA: two\nB: three\nC: x")
    m = model["messages"]
    assert m[0]["first_in_run"] and not m[0]["last_in_run"]
    assert not m[1]["first_in_run"] and m[1]["last_in_run"]


def test_default_viewer_prefers_demo_viewer_then_bystander():
    parsed = parse_conversation(CHAT)
    assert default_viewer(parsed, preferred="Neil") == "Neil"
    assert default_viewer(parsed, preferred="Nobody", main_sender="Isha") == "Kabir"


def test_rule_annotation_lands_on_right_message():
    parsed = parse_conversation(CHAT)
    notes = annotate(parsed, None)
    assert any(n["key"] == "social_exclusion" for n in notes[1])
    assert notes[0] == []


def test_ok_lol_is_not_supportive():
    parsed = parse_conversation(CHAT)
    notes = annotate(parsed, None)
    assert not any(n["key"] == "harmless_or_supportive" for n in notes[2])
    assert any(n["key"] == "harmless_or_supportive" for n in notes[3])


def test_demo_cases_have_viewers_in_chat():
    cases = json.load(open("data/demo_cases.json"))
    cases = cases if isinstance(cases, list) else cases.get("cases", list(cases.values()))
    for case in cases:
        text = case.get("conversation") or case.get("text") or ""
        if not text:
            continue
        model = build_chat_model(text, preferred_viewer=case.get("viewer"), group_name=case.get("group_name", ""))
        assert model["viewer"] == case.get("viewer")


def test_message_findings_bounds():
    model = build_chat_model(CHAT)
    assert message_findings(model, None) == [] and message_findings(model, 99) == []
    assert message_findings(model, 1)


def test_extra_findings_from_one_typed_message_show_as_chips():
    text = "Kabir: hi\nIsha: you are not welcome here"
    plain = build_chat_model(text, viewer="Isha")["messages"][1]["annotations"]
    extra = build_chat_model(text, viewer="Isha", extra_findings={1: ["social_exclusion", "harmless_or_supportive"]})
    labels = [a["key"] for a in extra["messages"][1]["annotations"]]
    assert plain == [] and labels == ["social_exclusion"]          # 'supportive' is never added this way


def test_common_unkind_phrases_are_flagged_by_rules():
    for phrase in ["I hate you", "you suck", "you are so annoying", "go away", "I'll insult you till the end of my life"]:
        notes = build_chat_model("Kabir: hi\nIsha: " + phrase, viewer="Kabir")["messages"][1]["annotations"]
        assert notes, phrase
