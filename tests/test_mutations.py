import json
from pathlib import Path
import pytest
from engines.mutation_tracker import compare_two, explain, track
from tests.fakes import FakeProvider

DATA = [d for d in json.loads((Path(__file__).resolve().parent.parent / "data" / "validation_dataset.json").read_text()) if d["group"] == "rumour"]
names = lambda step: {n for n, _ in step["changes"]}


def test_detects_removed_doubt_and_added_certainty():
    r = compare_two("I heard it might rain.", "It will definitely rain, confirmed.")
    assert {"Doubt removed", "More certainty"} <= names(r)


def test_detects_exaggeration_and_pressure():
    r = compare_two("A few kids were late.", "EVERYONE was late!! Share now before it gets deleted")
    assert {"Exaggeration", "Pressure to share"} <= names(r)


def test_detects_source_and_number_changes():
    r = compare_two("Someone said 2 phones went missing.", "The principal said 20 phones went missing.")
    assert {"Source changed", "Numbers changed"} <= names(r)


def test_detects_meaning_flip():
    assert "Possible meaning flip" in names(compare_two("He did take the pen.", "He did not take the pen."))


def test_detects_minimising():
    assert "Minimising" in names(compare_two("He broke the window.", "He just slightly broke the window, no big deal."))


def test_whole_word_matching_not_substrings():
    # "very" is hidden inside "every" and "all" inside "ball" - neither should count as exaggeration
    assert "Exaggeration" not in names(compare_two("a kid kicked the ball", "a kid kicked the ball hard"))
    assert "Exaggeration" not in names(compare_two("we saw them", "we saw them every once in a while".replace("every ", "")))


def test_identical_versions_no_changes():
    r = compare_two("same words here", "same words here")
    assert r["changes"] == [] and r["word_similarity"] == 100


def test_highlight_marks_added_and_removed():
    html = compare_two("the cat sat", "the dog sat")["highlight_html"]
    assert "<del" in html and "cat" in html and "<ins" in html and "dog" in html


def test_html_in_input_is_escaped():
    html = compare_two("hello", "<script>alert(1)</script>")["highlight_html"]
    assert "<script>" not in html


def test_needs_three_versions_and_works_with_many():
    with pytest.raises(ValueError):
        track(["only", "two"])
    t = track(["a b c", "a b d", "a x d", "a x y", "z x y"])
    assert len(t["versions"]) == 5 and len(t["steps"]) == 4 and len(t["certainty_path"]) == 5


def test_blank_versions_are_skipped():
    assert len(track(["one", "", "two", "three"])["versions"]) == 3


@pytest.mark.parametrize("item", DATA)
def test_dataset_rumours_become_more_certain(item):
    t = track(item["versions"])
    assert t["certainty_path"][-1] > t["certainty_path"][0]
    assert names(t["overall"]) & set(item["expected"])


def test_explain_offline_is_labelled_and_never_says_true_or_false():
    t = track(DATA[0]["versions"])
    outcome = explain(t, None)
    assert outcome.source == "offline"
    text = outcome.result.model_dump_json().lower()
    assert "is true" not in text and "is false" not in text


def test_explain_with_ai_uses_all_versions_and_code_findings():
    t = track(DATA[0]["versions"])
    reply = {"overall_change": "It got more certain.", "step_explanations": ["a", "b"], "questions_to_ask": ["Who said it?"]}
    provider = FakeProvider([reply])
    outcome = explain(t, provider)
    prompt = provider.prompts[0][1]
    assert outcome.source == "ai" and "Version 3" in prompt
    assert "More certainty" in prompt or "Doubt removed" in prompt
    assert "true or false" in prompt
