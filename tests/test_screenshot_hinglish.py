from engines.context_analyzer import analyse
from engines.screenshot_reader import detect_type, read_screenshot
from safety.escalation import check_escalation

PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 50


class FakeVision:
    def __init__(self, text=None, error=None):
        self.text, self.error, self.calls = text, error, 0

    def read_image(self, instruction, data, mime):
        self.calls += 1
        if self.error:
            raise self.error
        return self.text


def test_file_type_comes_from_bytes_not_name():
    assert detect_type(PNG) == "image/png"
    assert detect_type(b"\xff\xd8\xff\xe0abc") == "image/jpeg"
    assert detect_type(b"MZ this is a program") is None


def test_offline_says_it_needs_ai():
    text, error = read_screenshot(PNG, None)
    assert text == "" and "live AI" in error


def test_rejects_wrong_type_and_big_files_without_calling_ai():
    fake = FakeVision("Riya: hi")
    assert read_screenshot(b"not a picture", fake)[0] == ""
    assert read_screenshot(PNG + b"0" * (5 * 1024 * 1024), fake)[0] == ""
    assert fake.calls == 0


def test_good_screenshot_returns_text_with_personal_info_hidden():
    text, error = read_screenshot(PNG, FakeVision("Riya: call me on 9876543210\nTara: ok"))
    assert error == "" and "9876543210" not in text and "Tara: ok" in text


def test_not_a_chat_and_ai_failure_are_friendly():
    assert "does not look like a chat" in read_screenshot(PNG, FakeVision("NOT A CHAT"))[1]
    assert read_screenshot(PNG, FakeVision(error=RuntimeError("boom")))[1]


def test_offline_rules_understand_some_hinglish():
    hurtful = analyse("Arjun: tu bahut bekaar hai, tujhe koi pasand nahi", "", None).result
    assert "potentially_hurtful" in {c.category for c in hurtful.categories}
    rumour = analyse("Isha: suna hai party cancel ho gayi", "", None).result
    assert "unverified_rumour" in {c.category for c in rumour.categories}
    exclusion = analyse("Neil: isko nahi bulana", "", None).result
    assert "social_exclusion" in {c.category for c in exclusion.categories}


def test_hinglish_self_harm_triggers_escalation():
    assert check_escalation("main marna chahta hoon")
