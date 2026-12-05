"""Safety tests for the pretend classmates in the practice chat (offline, no AI)."""
from core.case_flow import full_conversation, send_live_message, simulated_indexes
from core.message_model import build_chat_model
from engines.classmate_sim import offline_replies, simulate_replies, tidy
from core.schemas import ClassmateReplies, SimReply
from views.iphone_chat import render_iphone_chat

CHAT = "Kabir: making a group\nNeil: don't add Arjun, he's so annoying\nIsha: why not?"


def _case():
    return {"conversation": CHAT, "viewer": "Isha", "context": ""}


def test_replies_only_from_people_in_the_chat_never_the_student():
    case = _case()
    send_live_message(case, "that wasn't kind", None, classmates=True)
    sims = [i for i in case["live"] if i["sim"]]
    assert sims and all(i["speaker"] in ("Kabir", "Neil") for i in sims)
    assert all(i["speaker"] != "Isha" for i in sims)


def test_offline_replies_are_labelled_not_ai():
    case = _case()
    send_live_message(case, "hello", None, classmates=True)
    assert all("not AI" in i["sim"] for i in case["live"] if i["sim"])
    model = build_chat_model(full_conversation(case), viewer="Isha", simulated=simulated_indexes(case))
    html = render_iphone_chat(model)
    assert "not AI" in html and "✦" in html


def test_ai_replies_are_filtered():
    bad = ClassmateReplies(replies=[SimReply(speaker="Kabir", text="you are an idiot"),
                                    SimReply(speaker="Stranger", text="hi"),
                                    SimReply(speaker="Neil", text="ok, fair"),
                                    SimReply(speaker="Kabir", text="x" * 500),
                                    SimReply(speaker="Kabir", text="third")])
    kept = tidy(bad, ["Kabir", "Neil"])
    assert [k.speaker for k in kept] == ["Neil", "Kabir"] and len(kept) <= 2
    assert all(len(k.text) <= 200 for k in kept)


def test_no_pretend_replies_when_danger_words_typed():
    case = _case()
    send_live_message(case, "I want to hurt myself", None, classmates=True)
    assert [i for i in case["live"] if i["sim"]] == []
    assert case["coach"]["outcome"].escalation["level"] != "none"


def test_no_one_to_reply_means_no_replies():
    replies, _ = simulate_replies("Isha: hi", [], None)
    assert replies == []


def test_hurtful_message_gets_calm_bystander_reaction_offline():
    out = offline_replies({"Conversation": "A: you are so stupid", "Allowed speakers": "Kabir, Neil"})
    assert any("wasn't ok" in r.text or "alright" in r.text for r in out.replies)
