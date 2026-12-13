"""
The deeper AI reading: Gemini reads the WHOLE chat (who said what to whom, tone, escalation, severity) and the
stages use what it found. Plain code checks every number and name first; offline mode keeps the labelled word rules.
"""
import copy
import json
from pathlib import Path

from core import case as casekit
from core import case_flow, case_story as story
from core.ai_reading import read
from core.message_model import build_chat_model
from engines.context_analyzer import analyse, numbered
from services.local_fallback import split_messages
from tests.fakes import FakeProvider

DEMOS = json.loads((Path(__file__).resolve().parent.parent / "data" / "demo_cases.json").read_text(encoding="utf-8"))
TRIP = next(d for d in DEMOS if d["name"] == "The Trip Group")

# What a deep live reading of The Trip Group could look like (numbers match the 7 messages of the chat)
TRIP_READING = {
    "summary": "Neil pushes to leave Arjun out, then a cheating rumour about him grows as it is retold.",
    "overall_level": "concerning",
    "categories": [
        {"category": "social_exclusion", "confidence": "high", "evidence": "don't add Arjun", "reason": "asks to leave him out",
         "severity": "moderate"},
        {"category": "unverified_rumour", "confidence": "high", "evidence": "I heard Arjun might have cheated",
         "reason": "no proof, and it gets more certain", "severity": "severe"},
    ],
    "observed_facts": ["Neil says not to add Arjun.", "Each retelling sounds more certain."],
    "uncertainty": "We don't know if anything happened in the maths test.",
    "next_steps": ["Don't forward it.", "Check in with Arjun."],
    "how_i_read_it": ["Neil starts by excluding Arjun.", "The 'I heard' claim is repeated and gets stronger.",
                      "Isha questions it at the end."],
    "escalation": "rising",
    "escalation_note": "From 'might have' in message 4 to 'definitely' in message 6.",
    "people": {"main_sender": "Neil", "target": "Arjun", "joined_in": ["Anya", "Zoya"], "supporters": ["Isha"]},
    "message_readings": [
        {"number": 1, "speaker": "Kabir", "role": "neutral", "tone": "planning", "labels": [], "severity": "none"},
        {"number": 2, "speaker": "Neil", "role": "started_it", "tone": "dismissive", "labels": ["social_exclusion"],
         "severity": "moderate", "note": "Asks the group to leave Arjun out."},
        {"number": 3, "speaker": "Kabir", "role": "joined_in", "tone": "going along", "labels": [], "severity": "mild",
         "note": "The 'lol' agrees with leaving Arjun out."},
        {"number": 4, "speaker": "Neil", "role": "started_it", "tone": "gossiping", "labels": ["unverified_rumour"],
         "severity": "moderate"},
        {"number": 5, "speaker": "Anya", "role": "joined_in", "tone": "passing it on", "labels": ["unverified_rumour"],
         "severity": "moderate"},
        {"number": 6, "speaker": "Zoya", "role": "joined_in", "tone": "certain, urging",
         "labels": ["unverified_rumour", "pressure_to_share"], "severity": "severe"},
        {"number": 7, "speaker": "Isha", "role": "supporter", "tone": "questioning", "labels": ["harmless_or_supportive"],
         "severity": "none"},
    ],
    "key_message": 4,
    "rumour_messages": [4, 5, 6],
    "repair_messages": [2],
    "spread": {"forward_pull": "high", "exaggeration": "high", "reason": "It is gossip about a test and says 'forward this'."},
}


def live_case(reading=TRIP_READING, demo=TRIP):
    case, outcome = case_flow.start_case(demo["conversation"], demo["context"], demo["other_side"],
                                         FakeProvider([copy.deepcopy(reading)]))
    case["viewer"] = demo["viewer"]
    return case, outcome


# ---------------------------------------------------------------- the prompt

def test_the_ai_gets_numbered_messages_and_is_asked_to_read_the_whole_chat():
    fake = FakeProvider([TRIP_READING])
    analyse(TRIP["conversation"], "", fake)
    _, prompt = fake.prompts[0]
    assert "[1] Kabir: making a new group for the trip" in prompt
    assert "[7] Isha:" in prompt
    for phrase in ["WHOLE conversation", "who says what to whom", "message_readings", "escalation", "severity", "spread"]:
        assert phrase.lower() in prompt.lower()


def test_numbers_match_the_messages_every_stage_uses():
    lines = numbered(TRIP["conversation"]).splitlines()
    assert len(lines) == len(split_messages(TRIP["conversation"]))
    assert lines[3].startswith("[4] Neil: I heard")


# ---------------------------------------------------------------- stages use the AI reading

def test_ai_decides_who_is_who_and_which_message_to_follow():
    case, outcome = live_case()
    assert outcome.source == "ai"
    assert story.people(case)["sender"] == "Neil" and story.people(case)["target"] == "Arjun"
    assert story.key_message(split_messages(story.working_chat(case)), case).startswith("I heard Arjun might")
    assert story.main_sender(case) == "Neil"


def test_ai_chooses_the_rumour_versions_and_the_lines_to_repair():
    case, _ = live_case()
    assert story.evolve_mode(case) == "rumour"
    versions = case_flow.ensure_versions(case)
    assert len(versions) == 3 and "definitely" in versions[2]
    assert case_flow.repair_picks(case) == [("Neil", "don't add Arjun, he's so annoying")]


def test_ai_can_pick_lines_the_word_rules_miss():
    # A polite-sounding message the word rules do not catch, but the AI flags in context.
    chat = "Maya: Let's all sit somewhere else tomorrow, Tia can figure it out\nRia: haha yes\nTia: where is everyone?"
    reading = {"summary": "Maya and Ria plan to leave Tia on her own.", "overall_level": "concerning",
               "categories": [{"category": "social_exclusion", "confidence": "medium", "evidence": "Tia can figure it out",
                               "severity": "moderate"}],
               "people": {"main_sender": "Maya", "target": "Tia"},
               "message_readings": [{"number": 1, "speaker": "Maya", "labels": ["social_exclusion"], "severity": "moderate"},
                                    {"number": 2, "speaker": "Ria", "labels": ["social_exclusion"], "severity": "mild",
                                     "role": "joined_in"},
                                    {"number": 3, "speaker": "Tia", "role": "targeted", "labels": [], "severity": "none"}],
               "key_message": 1, "repair_messages": [1], "spread": {"forward_pull": "low", "exaggeration": "low"}}
    assert casekit.messages_to_repair(split_messages(chat)) == []          # BEFORE: the word rules find nothing
    case, _ = live_case(reading, {"conversation": chat, "context": "", "other_side": "", "viewer": "Ria"})
    assert case_flow.repair_picks(case) == [("Maya", "Let's all sit somewhere else tomorrow, Tia can figure it out")]
    assert story.people(case) == {"target": "Tia", "sender": "Maya", "you": "Ria"}
    chips = build_chat_model(chat, case["analysis"].result)["messages"]
    assert [a["key"] for a in chips[0]["annotations"]] == ["social_exclusion"]


def test_a_joke_between_friends_is_not_flagged_when_the_ai_reads_it_in_context():
    chat = "Riya: you're so stupid lol 😂 you fell asleep on the bus again\nMeera: haha says you, you snored the whole way"
    offline = build_chat_model(chat, analyse(chat, "", None).result)
    assert any(a["key"] == "potentially_hurtful" for a in offline["messages"][0]["annotations"])  # BEFORE: rule chip
    reading = {"summary": "Two friends teasing each other; both are laughing.", "overall_level": "okay",
               "categories": [{"category": "harmless_or_supportive", "confidence": "medium", "evidence": "haha says you"}],
               "message_readings": [{"number": 1, "speaker": "Riya", "tone": "teasing", "labels": [], "severity": "none"},
                                    {"number": 2, "speaker": "Meera", "tone": "teasing back", "labels": [], "severity": "none"}],
               "escalation": "steady"}
    live = build_chat_model(chat, analyse(chat, "", FakeProvider([reading])).result)
    assert all(not m["annotations"] for m in live["messages"])                                  # AFTER: no false alarm


def test_ai_chips_are_labelled_as_the_ai_reading():
    case, _ = live_case()
    model = build_chat_model(story.working_chat(case), case["analysis"].result)
    chip = model["messages"][5]["annotations"]
    assert {a["key"] for a in chip} == {"unverified_rumour", "pressure_to_share"}
    assert all(a["source"] == "ai_reading" for a in chip)


# ---------------------------------------------------------------- the checks on the AI

def test_wrong_numbers_or_speakers_make_the_stages_fall_back_to_rules():
    shifted = copy.deepcopy(TRIP_READING)
    for r in shifted["message_readings"]:
        r["number"] += 1                                        # every speaker is now wrong
    shifted["people"] = {"main_sender": "Voldemort", "target": "Nobody"}   # not in the chat
    shifted["key_message"] = 99
    shifted["rumour_messages"] = [99]
    shifted["repair_messages"] = []
    case, _ = live_case(shifted)
    reading = story.ai(case)
    assert not reading["deep"] and reading["sender"] is None and reading["target"] is None and reading["key"] is None
    assert story.people(case)["target"] == "Arjun"              # word rules still work
    assert len(case_flow.ensure_versions(case)) == 3
    model = build_chat_model(story.working_chat(case), case["analysis"].result)
    assert any(a["source"] == "rules" for m in model["messages"] for a in m["annotations"])


def test_rumour_numbers_out_of_order_are_ignored():
    messages = split_messages(TRIP["conversation"])
    reading = copy.deepcopy(TRIP_READING)
    reading["rumour_messages"] = [6, 4, 5]
    from core.schemas import ContextAnalysis
    assert read(ContextAnalysis.model_validate(reading), messages)["rumour"] == []


def test_offline_mode_has_no_ai_reading_and_says_so():
    case, outcome = case_flow.start_case(TRIP["conversation"], "", "", None)
    assert outcome.source == "offline"
    assert not story.ai(case)["deep"]
    assert casekit.ripple_settings_ai(case["analysis"].result) is None
    settings, reasons = case_flow.ripple_settings(case)
    old, _ = casekit.ripple_settings_from(casekit.signals_from(case["analysis"].result))
    assert settings.share_chance == old.share_chance == 0.7                                # same as before
    assert not any("AI judgement" in r for r in reasons)


# ---------------------------------------------------------------- Ripple: AI inputs, fixed formula

def test_ripple_uses_the_ai_judgement_with_a_fixed_formula():
    case, _ = live_case()
    settings, reasons = case_flow.ripple_settings(case)
    # high pull 0.65 + severe harm 0.10 + rising 0.05 = 0.80 ; high exaggeration = 0.3
    assert (settings.share_chance, settings.mutation_chance) == (0.8, 0.3)
    assert all("AI judgement" in r and "Fixed rule" in r for r in reasons)
    again, _ = case_flow.ripple_settings(live_case()[0])
    assert again.share_chance == settings.share_chance          # same judgement -> same numbers, every time


def test_a_calm_ai_reading_gives_a_calm_simulation():
    calm = copy.deepcopy(TRIP_READING)
    calm["spread"] = {"forward_pull": "low", "exaggeration": "low"}
    calm["escalation"] = "calming"
    for c in calm["categories"]:
        c["severity"] = "mild"
    settings, _ = casekit.ripple_settings_for(live_case(calm)[0]["analysis"].result)
    assert (settings.share_chance, settings.mutation_chance) == (0.25, 0.1)


def test_share_chance_still_never_above_point_nine():
    from core.schemas import ContextAnalysis
    worst = ContextAnalysis(summary="x", escalation="rising", spread={"forward_pull": "high", "exaggeration": "high"},
                            categories=[{"category": "harassment_or_threat", "severity": "severe"}])
    assert casekit.ripple_settings_ai(worst)[0].share_chance <= 0.9


def test_practice_story_follows_the_most_serious_signal():
    signals = ["social_exclusion", "unverified_rumour"]
    assert casekit.scenario_for(signals).title == "Breaking News?"                       # fixed order
    assert casekit.scenario_for(signals, {"social_exclusion": "severe", "unverified_rumour": "mild"}).title == "The New Group"


# ---------------------------------------------------------------- safety stays on

def test_danger_words_still_trigger_help_even_if_the_ai_says_okay():
    chat = "Sam: I want to kill myself\nDev: lol"
    calm = {"summary": "Friends chatting.", "overall_level": "okay", "categories": [], "message_readings": []}
    outcome = analyse(chat, "", FakeProvider([calm]))
    assert outcome.source == "ai" and outcome.escalation["level"] == "urgent"


def test_ai_notes_still_pass_the_safety_filter():
    bad = copy.deepcopy(TRIP_READING)
    bad["message_readings"][1]["note"] = "Neil is a bully."
    bad["how_i_read_it"] = ["Get revenge on Neil."]
    outcome = analyse(TRIP["conversation"], "", FakeProvider([bad]))
    assert "bully" not in outcome.result.message_readings[1].note
    assert "revenge" not in outcome.result.how_i_read_it[0].lower()
    assert outcome.safety_problems
