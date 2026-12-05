"""A message the student types must be used by every stage, not only by Understand."""
import json
from pathlib import Path

from core import case_flow, case_story as story
from services.local_fallback import split_messages

DEMOS = json.loads((Path(__file__).resolve().parent.parent / "data" / "demo_cases.json").read_text(encoding="utf-8"))
BAD = "I'll insult you till the end of my life"


def make_case(name="The Lunch Table", typed=BAD):
    demo = next(d for d in DEMOS if d["name"] == name)
    case, _ = case_flow.start_case(demo["conversation"], demo["context"], demo["other_side"], None)
    case["viewer"] = demo["viewer"]
    before = case["analysis"].result.overall_level
    if typed:
        case_flow.send_live_message(case, typed, None, classmates=True)
    return case, before


def test_typed_message_joins_the_chat_every_stage_uses():
    case, _ = make_case()
    assert BAD in story.working_chat(case)
    assert story.working_chat(case) != case["conversation"]


def test_pretend_classmate_replies_are_not_part_of_the_working_chat():
    case, _ = make_case()
    simulated = [item["text"] for item in case.get("live", []) if item.get("sim")]
    assert simulated and all(text not in story.working_chat(case) for text in simulated)


def test_analysis_is_redone_with_the_typed_message():
    case, _ = make_case()
    categories = {c.category for c in case["analysis"].result.categories}
    assert "potentially_hurtful" in categories
    assert case["analysis"].result.overall_level in ("concerning", "serious")


def test_key_message_and_people_follow_the_typed_message():
    case, _ = make_case()
    names = story.people(case)
    assert story.key_message(split_messages(story.working_chat(case)), case) == BAD
    assert names["sender"] == case["viewer"]
    assert names["target"] not in (case["viewer"], "the Target")


def test_evolve_trace_and_repair_use_the_typed_message():
    case, _ = make_case("The Birthday Party Rumour")      # this chat has a rumour of its own
    assert story.evolve_mode(case) == "retold"
    assert case_flow.ensure_versions(case)[0] == BAD
    assert case_flow.repair_picks(case)[0][1] == BAD
    case_flow.make_rewrites(case, None)
    assert case["rewrite_sources"][0][1] == BAD
    a_name, a_account, _, _ = story.two_sides(case)
    assert a_name == case["viewer"] and BAD in a_account


def test_old_results_are_thrown_away_when_something_new_is_typed():
    case, _ = make_case(typed=None)
    case_flow.ensure_versions(case)
    case["ai_cache"] = {"x": 1}
    case_flow.send_live_message(case, BAD, None)
    assert "ai_cache" in case and "x" not in case["ai_cache"]
    assert case_flow.ensure_versions(case)[0] == BAD


def test_no_typed_message_changes_nothing():
    case, _ = make_case(typed=None)
    assert story.working_chat(case) == case["conversation"].rstrip()
    assert story.typed_concern(case) is None
