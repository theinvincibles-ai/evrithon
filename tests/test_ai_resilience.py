"""Bug 2026-12-15 (third report): gemini-3.5-flash-lite said 503 "high demand", then gemini-3.8-flash said 504 DEADLINE_EXCEEDED.
Google's side was busy. These tests check Evrithon copes: backoff with jitter, 504 treated as busy (not 'stop everything'),
busy models rest for a while, good answers are reused, and lighter 'thinking' is asked for."""

from core.schemas import ContextAnalysis
from services import llm_provider
from services.llm_provider import GeminiProvider, classify_error, get_provider
from tests.test_provider import Boom, FakeClient

GOOD = '{"summary": "ok", "overall_level": "unclear", "categories": []}'


def test_backoff_grows_and_has_jitter():
    waits = [llm_provider.backoff_wait(a) for a in range(3)]
    assert 1.5 <= waits[0] <= 2.5 and 3 <= waits[1] <= 4 and 6 <= waits[2] <= 7


def test_504_deadline_from_google_is_busy_not_a_local_timeout():
    assert classify_error(Boom("504 DEADLINE_EXCEEDED. Deadline expired before operation could complete.", 504)) == "busy"
    assert classify_error(Boom("503 UNAVAILABLE. This model is currently experiencing high demand.", 503)) == "busy"
    assert classify_error(TimeoutError("timed out")) == "timeout"


def test_503_then_504_then_third_model_answers(monkeypatch):
    waits = []
    monkeypatch.setattr(llm_provider.time, "sleep", waits.append)
    client = FakeClient({"lite": Boom("503 UNAVAILABLE high demand", 503), "flash": Boom("504 DEADLINE_EXCEEDED", 504), "other": GOOD})
    p = GeminiProvider("k", models=["lite", "flash", "other"], client=client)
    assert p.generate("task", [("X", "y")], ContextAnalysis).summary == "ok"
    assert client.models.calls == ["lite"] * 3 + ["flash"] * 3 + ["other"]
    assert waits[0] < waits[1]                                   # waits get longer


def test_busy_model_rests_and_others_go_first_next_time(monkeypatch):
    monkeypatch.setattr(llm_provider.time, "sleep", lambda s: None)
    client = FakeClient({"lite": Boom("503 UNAVAILABLE", 503), "flash": GOOD})
    p = GeminiProvider("k", models=["lite", "flash"], client=client)
    p.generate("task one", [("X", "y")], ContextAnalysis)
    client.models.calls.clear()
    p.generate("task two", [("X", "y")], ContextAnalysis)
    assert client.models.calls == ["flash"]                      # lite is resting, so it is not tried first
    p.resting_until["lite"] = 0                                  # rest is over: back to the normal order
    client.models.behaviours["lite"] = GOOD
    client.models.calls.clear()
    p.generate("task three", [("X", "y")], ContextAnalysis)
    assert client.models.calls == ["lite"]


def test_same_request_is_answered_from_memory():
    client = FakeClient({"lite": GOOD})
    p = GeminiProvider("k", models=["lite"], client=client)
    a = p.generate("task", [("X", "same chat")], ContextAnalysis)
    b = p.generate("task", [("X", "same chat")], ContextAnalysis)
    assert a == b and client.models.calls == ["lite"]
    p.generate("task", [("X", "different chat")], ContextAnalysis)
    assert client.models.calls == ["lite", "lite"]


def test_lighter_thinking_is_asked_for_and_dropped_if_a_model_refuses_it():
    seen = []

    class Models:
        calls = []

        def generate_content(self, model, contents, config):
            seen.append(config.thinking_config)
            if config.thinking_config is not None:
                raise Boom("400 INVALID_ARGUMENT thinking_level is not supported for this model", 400)
            return type("R", (), {"text": GOOD})()

    client = type("C", (), {"models": Models()})()
    p = GeminiProvider("k", models=["old"], client=client)
    assert p.generate("task", [("X", "y")], ContextAnalysis).summary == "ok"
    assert seen[0].thinking_level.name == llm_provider.THINKING_LEVEL and seen[1] is None
    assert "old" in p.no_thinking_setting


def test_provider_is_kept_per_session(monkeypatch):
    monkeypatch.setattr(llm_provider.config, "get_api_key", lambda: "k")
    monkeypatch.setattr(llm_provider, "GeminiProvider", lambda key: GeminiProvider(key, models=["m"], client=FakeClient({})))
    session_a, session_b = {}, {}
    first = get_provider(session_a)
    assert get_provider(session_a) is first                      # same user: same memory
    assert get_provider(session_b) is not first                  # another user never shares it
