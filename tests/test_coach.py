"""Tests for engines/coach.py (the AI coach pieces) with a fake AI, plus the provider's retry behaviour."""
import pytest

from core import case_flow
from engines import coach
from services import llm_provider
from services.llm_provider import GeminiProvider
from tests.fakes import FakeProvider
from tests.test_provider import Boom, FakeClient, FakeResponse

CHAT = "Kabir: hi\nAkash: what's up"


def test_coach_uses_the_ai_answer_for_how_it_might_land():
    ai = FakeProvider([{"categories": [{"category": "potentially_hurtful", "confidence": "high", "evidence": "insult you", "reason": "threatens insults"}],
                        "how_it_might_land": ["Akash might feel scared and targeted."], "risk_level": "concerning",
                        "kinder_version": "I'm really frustrated, can we talk calmly?", "why_it_helps": "It talks about feelings.",
                        "uncertainty": "We can't know if it is a joke."}])
    outcome = coach.coach_message(CHAT, "I'll insult you till the end of my life", ai)
    assert outcome.ok and outcome.source == "ai"
    assert outcome.result.how_it_might_land == ["Akash might feel scared and targeted."]
    assert outcome.result.kinder_version.startswith("I'm really frustrated")


def test_coach_offline_flags_hurtful_words_and_says_so():
    outcome = coach.coach_message(CHAT, "you are so stupid", None)
    assert outcome.source != "ai" and outcome.ai_error
    assert outcome.result.risk_level == "concerning" and "hurtful" in outcome.result.how_it_might_land[0].lower()


def test_coach_unsafe_ai_text_is_filtered():
    ai = FakeProvider([{"how_it_might_land": ["He is clearly a bully and an idiot."], "risk_level": "okay"}])
    outcome = coach.coach_message(CHAT, "hello", ai)
    assert "idiot" not in " ".join(outcome.result.how_it_might_land).lower()


def test_typed_message_is_judged_not_the_classmate_reply():
    case = {"conversation": CHAT, "viewer": "Akash", "context": ""}
    case_flow.send_live_message(case, "I hate you", None, classmates=True)
    assert case_flow.typed_index(case) == 2                       # the typed message, not a later pretend reply
    assert case["live"][-1]["sim"]                                # a pretend reply came after it


def test_simulation_explainer_and_summary_use_ai_when_available():
    ai = FakeProvider([{"what_happened": "23 of 25 people saw it.", "what_made_the_difference": "Verifying helped.", "what_to_try": ["Ask for a source."]}])
    out = coach.explain_simulation("Result: 23 of 25 people saw it.", ai)
    assert out.source == "ai" and out.result.what_happened == "23 of 25 people saw it."
    off = coach.explain_simulation("Result: 23 of 25 people saw it.", None)
    assert off.source != "ai" and off.result.what_to_try


def test_reply_review_ai_and_offline():
    chat = "Sana: no one cares about me\nPriya: hey, I care. want to talk?\nAman: lol drama"
    ai = FakeProvider([{"items": [{"speaker": "Priya", "text": "hey, I care. want to talk?", "effect": "helps", "why": "Shows care."},
                                  {"speaker": "Aman", "text": "lol drama", "effect": "hurts", "why": "Laughs it off."}], "summary": "ok"}])
    out = coach.review_replies(chat, ai)
    assert [i.effect for i in out.result.items] == ["helps", "hurts"] and out.source == "ai"
    off = coach.review_replies(chat, None)
    assert {i.speaker: i.effect for i in off.result.items} == {"Priya": "helps", "Aman": "hurts"}


def test_busy_ai_is_retried_before_giving_up(monkeypatch):
    monkeypatch.setattr(llm_provider.time, "sleep", lambda s: None)

    class Flaky:
        def __init__(self): self.n = 0
        def generate_content(self, model, contents, config):
            self.n += 1
            if self.n < 3:
                raise Boom("429 RESOURCE_EXHAUSTED", 429)
            return FakeResponse('{"answer": "worked"}')

    client = FakeClient({}); client.models = Flaky()
    from core.schemas import MirrorAnswer
    assert GeminiProvider("k", models=["a"], client=client).generate("t", [], MirrorAnswer).answer == "worked"
    assert client.models.n == 3


def test_health_check_without_key_says_so(monkeypatch):
    monkeypatch.setattr(llm_provider.config, "get_api_key", lambda: "")
    ok, message = llm_provider.health_check()
    assert not ok and "No Gemini API key" in message
