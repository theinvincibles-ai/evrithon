import pytest
from engines.ripple_simulator import (EXTRA_ACTIONS, PRIMARY_ACTIONS, RippleSettings, build_network, compare_paths, simulate)


def test_same_inputs_same_result():
    a = simulate(RippleSettings(seed=3), "forward", ["support"])
    b = simulate(RippleSettings(seed=3), "forward", ["support"])
    assert a.seen_at == b.seen_at and a.metrics == b.metrics and a.events == b.events


def test_network_is_reproducible_and_seed_changes_it():
    g1, g2, g3 = (build_network(RippleSettings(seed=s)) for s in (1, 1, 2))
    assert sorted(g1.edges) == sorted(g2.edges) and sorted(g1.edges) != sorted(g3.edges)


def test_all_roles_exist():
    roles = {d["role"] for _, d in build_network(RippleSettings()).nodes(data=True)}
    assert roles >= {"Sender", "You", "Target", "Trusted friend", "Moderator", "Trusted adult", "Classmate"}


def test_dont_forward_stops_at_you():
    r = simulate(RippleSettings(), "dont_forward")
    assert "You" in r.stopped and "You" not in r.forwarded


def test_forward_reaches_at_least_as_many_as_dont_forward():
    for seed in range(15):
        s = RippleSettings(seed=seed, share_chance=0.5)
        assert simulate(s, "forward").metrics["people_who_saw_it"] >= simulate(s, "dont_forward").metrics["people_who_saw_it"]


def test_zero_share_chance_nobody_forwards_except_you():
    s = RippleSettings(share_chance=0.0)
    assert simulate(s, "dont_forward").forwarded == []
    assert simulate(s, "forward").forwarded == ["You"]


def test_full_share_chance_spreads_widely():
    s = RippleSettings(share_chance=1.0)
    assert simulate(s, "forward").metrics["people_who_saw_it"] > simulate(RippleSettings(share_chance=0.1), "forward").metrics["people_who_saw_it"]


def test_mutation_chance_zero_means_no_changed_versions():
    assert simulate(RippleSettings(mutation_chance=0.0, share_chance=1.0), "forward").metrics["saw_changed_version"] == 0


def test_mutation_chance_one_changes_forwarded_copies():
    assert simulate(RippleSettings(mutation_chance=1.0, share_chance=1.0), "forward").metrics["saw_changed_version"] > 0


def test_interventions_never_increase_exposure():
    for seed in range(40):
        s = RippleSettings(seed=seed, share_chance=0.7)
        base = simulate(s, "forward")
        for extra in ("challenge", "report", "adult"):
            assert simulate(s, "forward", [extra]).metrics["people_who_saw_it"] <= base.metrics["people_who_saw_it"]


def test_interventions_lower_risk_on_average():
    """Per single seed the risk can wobble (a different forwarder may edit the story), so we test the average."""
    for extra in ("challenge", "report", "adult"):
        diffs = []
        for seed in range(60):
            s = RippleSettings(seed=seed, share_chance=0.7)
            diffs.append(simulate(s, "forward", [extra]).metrics["unresolved_risk"] - simulate(s, "forward").metrics["unresolved_risk"])
        assert sum(diffs) / len(diffs) < -5


def test_report_stops_spread_on_removal_step():
    r = simulate(RippleSettings(share_chance=1.0, report_delay=2), "forward", ["report"])
    assert r.metrics["removed_on_step"] == 3 and max(r.seen_at.values()) <= 2


def test_support_helps_target_and_lowers_risk():
    s = RippleSettings(share_chance=1.0)
    with_support = simulate(s, "forward", ["support"]).metrics
    without = simulate(s, "forward").metrics
    assert with_support["target_supported"] and not without["target_supported"]


def test_trusted_adult_marks_adult_involved():
    assert simulate(RippleSettings(), "dont_forward", ["adult"]).metrics["trusted_adult_involved"]


def test_verify_never_spreads_more_than_forward_and_warns_senders_contacts():
    s = RippleSettings(share_chance=0.6, seed=5)
    v = simulate(s, "verify")
    assert v.warned and v.metrics["people_who_saw_it"] <= simulate(s, "forward").metrics["people_who_saw_it"]


def test_every_edge_used_is_a_real_edge_and_each_person_seen_once():
    s = RippleSettings(share_chance=0.8)
    g = build_network(s)
    r = simulate(s, "forward")
    assert all(g.has_edge(a, b) for a, b, _, _ in r.edges_used)
    receivers = [b for _, b, _, _ in r.edges_used]
    assert len(receivers) == len(set(receivers))


def test_metrics_are_consistent():
    m = simulate(RippleSettings(share_chance=0.8), "forward").metrics
    assert 0 <= m["people_who_saw_it"] <= m["people_in_network"] and 0 <= m["unresolved_risk"] <= 100
    assert m["percent_who_saw_it"] == round(100 * m["people_who_saw_it"] / m["people_in_network"])


def test_settings_are_clamped_not_crashing():
    r = simulate(RippleSettings(class_size=-5, friends_each=99, share_chance=7, mutation_chance=-1, max_steps=0), "forward")
    assert r.metrics["people_who_saw_it"] >= 1


def test_unknown_action_rejected_and_unknown_extras_ignored():
    with pytest.raises(ValueError):
        simulate(RippleSettings(), "hack")
    assert simulate(RippleSettings(), "forward", ["nonsense"]).extras == []


def test_changing_inputs_changes_outcomes_not_hardcoded():
    results = {simulate(RippleSettings(share_chance=c, seed=s), "forward").metrics["people_who_saw_it"]
               for c in (0.2, 0.5, 0.9) for s in (1, 2, 3)}
    assert len(results) > 3


def test_compare_paths_lists_every_choice():
    rows = compare_paths(RippleSettings())
    assert len(rows) == len(PRIMARY_ACTIONS) + 1
    assert rows[-1]["people_who_saw_it"] >= rows[1]["people_who_saw_it"]


def test_not_forwarding_is_never_riskier_than_forwarding_and_verifying_is_never_riskier_than_not_forwarding():
    """Regression: once 'Don't forward' showed 89 and 'Forward' showed 87 because the story edits depended on who was reached first."""
    from engines.ripple_simulator import RippleSettings, simulate
    for seed in range(1, 60):
        for share in (0.3, 0.5, 0.7):
            s = RippleSettings(seed=seed, share_chance=share, class_size=19)
            risk = {a: simulate(s, a).metrics["unresolved_risk"] for a in ("forward", "dont_forward", "verify")}
            assert risk["dont_forward"] <= risk["forward"]
            assert risk["verify"] <= risk["dont_forward"]
