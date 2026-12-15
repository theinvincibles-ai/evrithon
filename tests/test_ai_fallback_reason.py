"""Bug 2026-12-15: the live app showed "Offline rules (not AI). The AI service had a problem." with no reason,
although "Test AI connection" worked. A Gemini server error (503 overloaded / 500 internal) was classed as "other",
so Evrithon gave up without trying the next model name, hid the technical reason, and kept the offline result for the whole case."""

from core import case_flow
from core import orchestrator
from core.schemas import ContextAnalysis, MirrorAnswer
from services import llm_provider
from services.llm_provider import GeminiProvider, classify_error
from tests.test_provider import Boom, FakeClient

GOOD = '{"summary": "A rumour about Arjun.", "overall_level": "concerning", "categories": []}'
CHAT = "Neil: I heard Arjun might have cheated in the maths test\nAnya: Arjun cheated in the maths test apparently"


def test_server_errors_count_as_busy():
    assert classify_error(Boom("503 UNAVAILABLE. The model is overloaded. Please try again later.", 503)) == "busy"
    assert classify_error(Boom("500 INTERNAL. An internal error has occurred.", 500)) == "busy"


def test_busy_model_is_retried_then_next_model_is_used(monkeypatch):
    monkeypatch.setattr(llm_provider.time, "sleep", lambda s: None)
    client = FakeClient({"lite": Boom("503 UNAVAILABLE overloaded", 503), "flash": GOOD})
    p = GeminiProvider("k", models=["lite", "flash"], client=client)
    assert p.generate("task", [("X", "y")], ContextAnalysis).overall_level == "concerning"
    assert client.models.calls == ["lite", "lite", "lite", "flash"] and p.model_used == "flash"


def test_unknown_error_tries_next_model_without_waiting(monkeypatch):
    monkeypatch.setattr(llm_provider.time, "sleep", lambda s: (_ for _ in ()).throw(AssertionError("should not wait")))
    client = FakeClient({"lite": Boom("400 INVALID_ARGUMENT something odd", 400), "flash": '{"answer": "hi"}'})
    p = GeminiProvider("k", models=["lite", "flash"], client=client)
    assert p.generate("task", [("X", "y")], MirrorAnswer).answer == "hi"
    assert client.models.calls == ["lite", "flash"]


def test_fallback_message_shows_the_real_reason(monkeypatch):
    monkeypatch.setattr(llm_provider.time, "sleep", lambda s: None)
    client = FakeClient({"lite": Boom("503 UNAVAILABLE overloaded", 503)})
    p = GeminiProvider("k", models=["lite"], client=client)
    out = case_flow.analyse(CHAT, "", p)
    assert out.source == "offline"
    assert "busy" in out.ai_error and "Technical reason" in out.ai_error and "503" in out.ai_error


def test_try_the_ai_again_replaces_the_offline_reading(monkeypatch):
    monkeypatch.setattr(llm_provider.time, "sleep", lambda s: None)
    busy = GeminiProvider("k", models=["lite"], client=FakeClient({"lite": Boom("503 UNAVAILABLE", 503)}))
    case, outcome = case_flow.start_case(CHAT, "", "", busy)
    assert outcome.source == "offline"
    assert case_flow.retry_analysis(case, busy) is False and case["analysis"].source == "offline"
    working = GeminiProvider("k", models=["lite"], client=FakeClient({"lite": GOOD}))
    assert case_flow.retry_analysis(case, working) is True
    assert case["analysis"].source == "ai" and case["ai_cache"] == {}


def test_unexpected_errors_are_not_silent():
    def broken(provider, clean):
        raise KeyError("summary")
    out = orchestrator.run({"Conversation": "hi"}, broken, lambda clean: ContextAnalysis(summary="x"), object())
    assert out.source == "offline" and "KeyError" in out.ai_error and "summary" in out.ai_error



# Bug 2026-12-15 (second report): after the first fix the message said only
# "None of the Gemini model names worked ... models/gemini-2.5-flash is no longer available to new users".
# That was the LAST backup model's error. It hid why gemini-3.5-flash-lite (the first model) failed.

def test_message_is_about_the_first_real_problem_and_lists_every_model(monkeypatch):
    monkeypatch.setattr(llm_provider.time, "sleep", lambda s: None)
    client = FakeClient({"lite": Boom("429 RESOURCE_EXHAUSTED quota", 429), "flash": Boom("404 NOT_FOUND no longer available", 404)})
    p = GeminiProvider("k", models=["lite", "flash"], client=client)
    out = case_flow.analyse(CHAT, "", p)
    assert out.source == "offline"
    assert "rate limit" in out.ai_error                         # the first model's real problem, not "model names"
    assert "lite -> " in out.ai_error and "429" in out.ai_error
    assert "flash -> " in out.ai_error and "404" in out.ai_error


def test_retired_models_are_not_in_the_default_list():
    import config
    assert config.DEFAULT_MODELS[0] == "gemini-3.5-flash-lite"
    assert not any(m.startswith(("gemini-2.", "gemini-1.")) for m in config.DEFAULT_MODELS)


def test_connection_test_also_runs_a_real_chat_reading(monkeypatch):
    calls = []

    class Fake(GeminiProvider):
        def __init__(self, key):
            super().__init__(key, models=["lite"], client=FakeClient({"lite": '{"ok": true}'}))

        def generate(self, task, parts, schema, temperature=0.2):
            calls.append(schema.__name__)
            raise llm_provider.ProviderError("malformed", "The AI gave an answer in the wrong format.", detail="lite -> ValidationError")

    monkeypatch.setattr(llm_provider.config, "get_api_key", lambda: "k")
    monkeypatch.setattr(llm_provider, "GeminiProvider", Fake)
    ok, message = llm_provider.health_check()
    assert calls == ["ContextAnalysis"] and not ok and "wrong format" in message and "lite -> " in message
