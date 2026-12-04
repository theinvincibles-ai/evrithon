"""Fake AI providers used in tests, so tests never need internet or a real key."""
import json
from services.llm_provider import LLMProvider, ProviderError


class FakeProvider(LLMProvider):
    """Replies with whatever JSON we give it. Remembers every prompt it was sent."""
    name = "fake"
    model_used = "fake-model"

    def __init__(self, replies):
        self.replies = list(replies)
        self.prompts = []
        self.temperatures = []

    def generate_text(self, system, prompt, temperature):
        self.prompts.append((system, prompt))
        self.temperatures.append(temperature)
        reply = self.replies.pop(0) if len(self.replies) > 1 else self.replies[0]
        if isinstance(reply, Exception):
            raise reply
        return reply if isinstance(reply, str) else json.dumps(reply)
