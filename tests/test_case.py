"""Tests for the Case Studio hand-offs (core/case.py): each step must really use what the step before found."""
import json
from pathlib import Path

import pytest

from core import case as casekit
from engines.context_analyzer import analyse
from engines.ripple_simulator import RippleSettings, simulate
from services.local_fallback import split_messages

CASES = json.loads((Path(__file__).resolve().parent.parent / "data" / "demo_cases.json").read_text())
TRIP = next(c for c in CASES if c["name"] == "The Trip Group")
GAME = next(c for c in CASES if c["name"] == "The Game Chat")
LOW = next(c for c in CASES if c["name"] == "The Quiet Classmate")


def signals(case):
    return casekit.signals_from(analyse(case["conversation"], "", None).result)


def test_signals_come_from_the_analysis_and_ignore_calm_ones():
    assert {"social_exclusion", "unverified_rumour"} <= set(signals(TRIP))
    assert "harmless_or_supportive" not in signals({"conversation": "Riya: congrats!! proud of you"})
    assert signals({"conversation": "Rohan: nice job today 🙄"}) == []


def test_ripple_setup_depends_on_signals():
    calm, _ = casekit.ripple_settings_from([])
    rumour, why = casekit.ripple_settings_from(["unverified_rumour"])
    both, _ = casekit.ripple_settings_from(["unverified_rumour", "social_exclusion", "potentially_hurtful"])
    assert (calm.share_chance, rumour.share_chance, both.share_chance) == (0.35, 0.6, 0.8)
    assert rumour.mutation_chance > calm.mutation_chance
    assert any("Rumour" in line for line in why)
    assert both.share_chance > rumour.share_chance > calm.share_chance


def test_share_chance_never_above_point_nine():
    s, _ = casekit.ripple_settings_from(casekit.REAL_SIGNALS)
    assert s.share_chance <= 0.9


def test_a_rumour_chat_spreads_more_than_a_calm_setup():
    rumour, _ = casekit.ripple_settings_from(["unverified_rumour", "social_exclusion"])
    calm, _ = casekit.ripple_settings_from([])
    assert simulate(rumour, "forward").metrics["people_who_saw_it"] >= simulate(calm, "forward").metrics["people_who_saw_it"]


def test_rumour_versions_are_pulled_from_the_chat_in_order():
    versions = casekit.extract_rumour_versions(split_messages(TRIP["conversation"]))
    assert len(versions) == 3
    assert versions[0].startswith("I heard Arjun might") and "definitely" in versions[2]


def test_no_rumour_means_no_versions():
    assert casekit.extract_rumour_versions(split_messages(GAME["conversation"])) == []


def test_target_name_is_a_non_speaker():
    assert casekit.target_name(split_messages(TRIP["conversation"])) == "Arjun"
    assert casekit.target_name(split_messages("Dev: hi\nSam: hello")) == "the Target"


def test_main_sender_and_account():
    messages = split_messages(GAME["conversation"])
    assert casekit.main_sender(messages) == "Dev"
    account = casekit.account_from_speaker(messages, "Dev")
    assert account.startswith("I'm Dev.") and "useless" in account and "sorry, I'm still learning" not in account
    assert casekit.main_sender(split_messages("A: hi\nB: hello")) is None


def test_messages_to_repair_are_the_hurtful_ones_only():
    picked = casekit.messages_to_repair(split_messages(GAME["conversation"]))
    assert len(picked) == 2 and all(speaker == "Dev" for speaker, _ in picked)
    assert casekit.messages_to_repair(split_messages("A: nice job\nB: thanks")) == []


def test_scenario_matches_strongest_signal():
    assert casekit.scenario_for(["social_exclusion", "unverified_rumour"]).title == "Breaking News?"
    assert casekit.scenario_for(["emotional_distress", "unverified_rumour"]).title == "The Quiet Classmate"
    assert casekit.scenario_for([]).title  # falls back safely


def test_flag_indices_colour_the_right_messages():
    flagged, rumour = casekit.flag_indices(split_messages(TRIP["conversation"]))
    assert 1 in flagged and 3 in rumour


def test_better_plan_lowers_risk_and_exposure_for_every_demo_case():
    for case in CASES:
        settings, _ = casekit.ripple_settings_from(signals(case))
        before, after = casekit.risk_before_after(settings)
        assert after["unresolved_risk"] < before["unresolved_risk"]
        assert after["people_who_saw_it"] <= before["people_who_saw_it"]


def test_report_has_real_numbers_and_survives_skipped_steps():
    case = casekit.new_case(TRIP["conversation"])
    case["analysis"] = analyse(TRIP["conversation"], "", None)
    settings, _ = casekit.ripple_settings_from(signals(TRIP))
    summary = casekit.report_summary(case, settings)
    assert summary["risk_before"] > summary["risk_after"] and summary["certainty"] is None
    text = casekit.report_markdown(case, settings)
    assert "Evrithon case report" in text and "hypothetical" in text.lower() and "112" in text


def test_case_pipeline_end_to_end_offline_for_each_demo_case():
    from engines.empathy_repair import rewrite
    from engines.integrity_mirror import run_mirror
    from engines.mutation_tracker import explain, track
    for demo in CASES:
        messages = split_messages(demo["conversation"])
        analysis = analyse(demo["conversation"], "", None)
        assert analysis.ok
        versions = casekit.extract_rumour_versions(messages)
        if len(versions) >= 3:
            assert explain(track(versions), None).ok
        sender = casekit.main_sender(messages)
        if sender:
            assert run_mirror(casekit.account_from_speaker(messages, sender), demo["other_side"], "", None).ok
        for _, text in casekit.messages_to_repair(messages):
            assert rewrite(text, None).ok


def test_user_text_in_html_blocks_is_escaped():
    from views import theme
    html = theme.chat([("<b>x</b>", "<script>alert(1)</script>")])
    assert "<script>" not in html and "&lt;script&gt;" in html
    assert "<script>" not in theme.stepper(["a"], ["<img src=x>"], 0)
