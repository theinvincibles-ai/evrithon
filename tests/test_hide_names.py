"""Added 16 Dec: Gemini never sees the senders' names in the Understand reading."""
from engines.context_analyzer import analyse
from safety.privacy import bring_back_names, hide_names
from tests.fakes import FakeProvider

CHAT = "Neil: I heard Arjun might have cheated\nArjun: what?? neil stop\nAnya: forward this"


def test_hide_names_swaps_every_sender_and_mentions():
    hidden, names = hide_names(CHAT)
    for name in ("Neil", "neil", "Arjun", "Anya"):
        assert name not in hidden
    assert set(names.values()) == {"Neil", "Arjun", "Anya"}
    assert bring_back_names(hidden, names).lower() == CHAT.lower()


def test_gemini_gets_labels_and_the_student_sees_real_names():
    hidden, names = hide_names(CHAT)
    arjun = [label for label, name in names.items() if name == "Arjun"][0]
    neil = [label for label, name in names.items() if name == "Neil"][0]
    reply = {"summary": f"{neil} shares a claim about {arjun}.", "overall_level": "concerning",
             "categories": [{"category": "unverified_rumour", "confidence": "medium",
                             "evidence": f"I heard {arjun} might have cheated", "reason": "Unchecked claim."}],
             "next_steps": [f"Check in with {arjun.lower()} privately."]}
    fake = FakeProvider([reply])
    outcome = analyse(CHAT, "Neil and Arjun are classmates", fake)
    system, prompt = fake.prompts[0]
    for name in ("Neil", "Arjun", "Anya"):
        assert name not in prompt and name.lower() not in prompt
    assert outcome.source == "ai"
    assert outcome.result.summary == "Neil shares a claim about Arjun."
    assert outcome.result.categories[0].evidence == "I heard Arjun might have cheated"
    assert "Arjun" in outcome.result.next_steps[0]


def test_pretend_classmates_answer_with_real_names_but_ai_never_sees_them():
    from engines.classmate_sim import simulate_replies
    chat = "Rohan: did you see the trip photos\nPriya: yes they were fun\nIsha: hey guys"
    hidden, names = hide_names(chat)
    rohan = [label for label, name in names.items() if name == "Rohan"][0]
    fake = FakeProvider([{"replies": [{"speaker": rohan, "text": "hey Isha, welcome!"}]}])
    replies, outcome = simulate_replies(chat, ["Rohan", "Priya"], fake)
    assert "Rohan" not in fake.prompts[0][1] and "Priya" not in fake.prompts[0][1]
    assert replies and replies[0].speaker == "Rohan"
