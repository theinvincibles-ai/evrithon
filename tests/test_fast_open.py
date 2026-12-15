"""Opening an example used to wait for Gemini's full chat reading before ANYTHING appeared (one slow call,
longer when Google is busy). Now the case opens at once with the quick offline check, then Gemini fills in.
Example readings are kept, so the next open of the same example needs no AI call."""
from pathlib import Path

from streamlit.testing.v1 import AppTest

import views.common as common
from core import case_flow
from core.schemas import ContextAnalysis
from views_new import home

CHAT = "Neil: I heard Arjun cheated in the maths test\nAnya: forward this to everyone"


class Counting:
    name, model_used = "fake", "fake"

    def __init__(self):
        self.calls = []

    def generate(self, task, parts, schema, temperature=0.2):
        self.calls.append(schema.__name__)
        if schema is ContextAnalysis:
            return schema.model_validate({"summary": "AI reading", "overall_level": "concerning", "categories": []})
        return schema.model_construct()


def test_start_case_ai_later_opens_with_offline_and_marks_pending():
    llm = Counting()
    case, outcome = case_flow.start_case(CHAT, "", "", llm, ai_later=True)
    assert llm.calls == [] and outcome.source == "offline" and case["ai_pending"]
    assert case_flow.finish_ai_reading(case, llm) is True
    assert llm.calls == ["ContextAnalysis"] and case["analysis"].source == "ai" and not case["ai_pending"]
    assert case_flow.finish_ai_reading(case, llm) is False and llm.calls == ["ContextAnalysis"]   # only once


def test_offline_mode_has_nothing_pending():
    case, _ = case_flow.start_case(CHAT, "", "", None, ai_later=True)
    assert not case["ai_pending"]


def test_example_opens_then_ai_fills_in_and_second_open_needs_no_call(monkeypatch):
    llm = Counting()
    monkeypatch.setattr(common, "get_provider", lambda *a, **k: llm)
    home.EXAMPLE_READINGS.clear()
    app = str(Path(__file__).resolve().parent.parent / "app.py")

    at = AppTest.from_file(app, default_timeout=60).run()
    [b for b in at.button if b.label == "Open this case"][0].click()
    at.run()
    assert not at.exception
    assert at.session_state["case"]["analysis"].source == "ai" and llm.calls.count("ContextAnalysis") == 1
    assert len(home.EXAMPLE_READINGS) == 1

    second = AppTest.from_file(app, default_timeout=60).run()      # another visitor, same example
    [b for b in second.button if b.label == "Open this case"][0].click()
    second.run()
    assert second.session_state["case"]["analysis"].source == "ai"
    assert llm.calls.count("ContextAnalysis") == 1                   # no new AI call
