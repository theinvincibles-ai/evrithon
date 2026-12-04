import pytest
from core.schemas import Scenario
from engines.empathy_repair import generate_scenario, load_scenarios, perspective, rewrite
from safety.output_guard import find_problems
from tests.fakes import FakeProvider

RW = {"rewrite": "I'm upset because I don't think this idea works. Can we talk about it?", "intent_kept": "disagree",
      "what_changed": ["removed insult"], "why_it_helps": "calmer"}


def test_offline_rewrite_removes_hurtful_words_and_explains():
    o = rewrite("This is the stupidest idea ever, shut up!!", None)
    text = o.result.rewrite.lower()
    assert "shut up" not in text and "stupid" not in text.replace("stupidest", "")
    assert o.result.what_changed and o.source == "offline"


def test_offline_rewrite_leaves_kind_messages_alone():
    o = rewrite("Thanks for helping me today", None)
    assert o.result.rewrite == "Thanks for helping me today" and "No known hurtful" in o.result.what_changed[0]


def test_offline_rewrite_has_no_unsafe_output():
    for msg in ["you are an idiot", "STOP TAGGING ME!!!", "nobody cares about your useless project"]:
        out = rewrite(msg, None).result
        assert find_problems(out.rewrite) == []


def test_ai_rewrite_is_labelled_and_keeps_intent():
    p = FakeProvider([RW])
    o = rewrite("This idea is stupid", p)
    assert o.source == "ai" and "talk" in o.result.rewrite and o.result.intent_kept
    assert "KEEP the legitimate point" in p.prompts[0][1]


def test_unsafe_ai_rewrite_is_blocked():
    bad = dict(RW, rewrite="Get revenge on him, he is an idiot.")
    o = rewrite("msg here", FakeProvider([bad]))
    assert "revenge" not in o.result.rewrite and "idiot" not in o.result.rewrite


def test_rewrite_rejects_empty_and_long():
    assert not rewrite("", None).ok and not rewrite("x" * 1500, None).ok


def test_perspective_offline_and_ai():
    assert perspective("a rumour spread", None).result.questions
    reply = {"questions": ["How might they feel?"], "possible_feelings": ["hurt"], "reminder": "Tell an adult."}
    assert perspective("a rumour spread", FakeProvider([reply])).source == "ai"


def test_scenarios_are_valid_safe_and_have_helpful_and_harmful_choices():
    bank = load_scenarios()
    assert len(bank) >= 5
    for s in bank:
        kinds = {c.kindness for c in s.choices}
        assert 2 in kinds and 0 in kinds                   # a helpful AND a harmful option to learn from
        assert find_problems(s.situation) == [] and all(find_problems(c.text) == [] for c in s.choices)


def test_no_scenario_blames_the_target():
    for s in load_scenarios():
        for c in s.choices:
            if c.kindness == 2:
                assert "fix" not in c.text.lower() and "ignore the bully" not in c.text.lower()


def test_generate_scenario_offline_returns_practice_story_and_is_seeded():
    a, b = generate_scenario("anything", None, seed=2), generate_scenario("anything", None, seed=2)
    assert a.source == "offline" and a.result.title == b.result.title


def test_generate_scenario_ai_validates_schema():
    good = {"title": "T", "situation": "S", "choices": [{"text": "a", "outcome": "o", "kindness": 2}, {"text": "b", "outcome": "o", "kindness": 0}], "lesson": "L"}
    o = generate_scenario("topic", FakeProvider([good]))
    assert o.source == "ai" and isinstance(o.result, Scenario)
    one_choice = dict(good, choices=good["choices"][:1])
    o2 = generate_scenario("topic", FakeProvider([one_choice]))
    assert o2.source == "offline"       # bad AI output -> safe fallback
