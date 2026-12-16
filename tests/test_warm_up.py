"""Added 16 Dec: the demo warm-up reads every example once, then opening them needs no AI call."""

from tests.fakes import FakeProvider
from views_new import home

READING = {"summary": "Person A shares a claim.", "overall_level": "concerning", "categories": []}


def test_warm_up_reads_every_example_once(monkeypatch):
    home.EXAMPLE_READINGS.clear()
    fake = FakeProvider([READING])
    monkeypatch.setattr(home, "provider", lambda: fake)
    ready, total = home.warm_up_examples()
    assert ready == total == len(home.case_page.demo_cases())
    calls = len(fake.prompts)
    assert home.warm_up_examples() == (total, total)
    assert len(fake.prompts) == calls          # second time: nothing asked again
    home.EXAMPLE_READINGS.clear()


def test_warm_up_offline_does_nothing(monkeypatch):
    home.EXAMPLE_READINGS.clear()
    monkeypatch.setattr(home, "provider", lambda: None)
    ready, total = home.warm_up_examples()
    assert ready == 0 and total > 0
