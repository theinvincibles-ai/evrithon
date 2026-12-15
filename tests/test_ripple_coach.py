"""Tests for the Ripple AI coach: score parts, "try next", roles-only facts, number check and offline text."""

from core import case_story as story
from engines import coach
from engines.ripple_simulator import EXTRA_ACTIONS, PRIMARY_ACTIONS, RippleSettings, best_next_choice, simulate
from tests.fakes import FakeProvider


def test_score_parts_add_up_and_formula_is_unchanged():
    s = RippleSettings()
    for action in PRIMARY_ACTIONS:
        for extras in ([], ["support"], ["report"], ["adult", "challenge"]):
            m = simulate(s, action, extras).metrics
            assert abs(sum(m["risk_parts"].values()) - m["unresolved_risk"]) <= 1
    m = simulate(s, "forward").metrics          # same numbers as before the coach was added
    assert (m["people_who_saw_it"], m["saw_changed_version"], m["unresolved_risk"]) == (16, 15, 59)
    assert m["risk_parts"] == {"saw_it": 32, "changed_version": 12, "target_alone": 0, "nobody_reported": 15}


def test_try_next_is_picked_by_the_rules_and_is_lower():
    s = RippleSettings()
    best = best_next_choice(s, "forward")
    assert best["metrics"]["unresolved_risk"] == 6 < 59
    assert best["action"] in PRIMARY_ACTIONS and all(e in EXTRA_ACTIONS for e in best["extras"])
    assert best_next_choice(s, best["action"], best["extras"]) is None   # nothing beats the best


def test_facts_have_roles_only_no_names():
    m = simulate(RippleSettings(), "forward").metrics
    facts = story.simulation_facts("Forward the message", [], m, [{"label": "Don't forward it", "saw": 3, "risk": 21}],
                                   best_next_choice(RippleSettings(), "forward"))
    assert "the Target" in facts and "Score parts" in facts and "Try next" in facts
    assert "Arjun" not in facts and "“" not in facts


def _facts():
    m = simulate(RippleSettings(), "forward").metrics
    return m, story.simulation_facts("Forward the message", [], m, [], None)


def test_ai_answer_with_made_up_number_falls_back_to_offline():
    m, facts = _facts()
    bad = FakeProvider([{"what_happened": "99 people saw it.", "why_it_spread": ["It spread."], "what_to_try": ["Pause."]}])
    out = coach.explain_simulation(facts, bad, m)
    assert out.source != "ai" and "number" in out.ai_error
    assert out.result.why_it_spread[0].startswith("16 of 25")


def test_ai_answer_with_real_numbers_is_used():
    m, facts = _facts()
    good = FakeProvider([{"what_happened": "16 of 25 people saw it.", "why_it_spread": ["15 people saw a changed version."],
                          "what_to_try": ["Pause before forwarding."]}])
    out = coach.explain_simulation(facts, good, m)
    assert out.source == "ai" and out.result.why_it_spread == ["15 people saw a changed version."]


def test_offline_explanation_uses_rule_numbers():
    m, facts = _facts()
    out = coach.explain_simulation(facts, None, m)
    assert out.source != "ai"
    assert any("+15 points" in w for w in out.result.why_it_spread)


def test_case_summary_facts_have_roles_not_names():
    import json
    from pathlib import Path

    from core import case as casekit
    from core import case_flow
    from services.local_fallback import split_messages

    demos = json.loads((Path(__file__).resolve().parent.parent / "data" / "demo_cases.json").read_text())
    for demo in demos:
        case, _ = case_flow.start_case(demo["conversation"], "", demo.get("other_side", ""), None)
        case["viewer"] = demo["viewer"]
        settings, _ = case_flow.ripple_settings(case)
        facts = story.summary_facts(case, casekit.report_summary(case, settings))
        for speaker in {s for s, _ in split_messages(demo["conversation"])}:
            if speaker not in ("You", "(unknown)"):
                assert not __import__("re").search(rf"\b{speaker}\b", facts), (demo["name"], speaker)
        names = story.people(case)
        assert names["target"] not in facts or names["target"] == "the Target", demo["name"]
