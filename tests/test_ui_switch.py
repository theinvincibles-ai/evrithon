"""The app (New UI only) runs, starts cases and walks every stage (AppTest, offline mode)."""
from pathlib import Path

from streamlit.testing.v1 import AppTest

CHAT = "Kabir: making a group\nNeil: don't add Arjun, he's so annoying\nKabir: ok lol\nIsha: are you ok Arjun?"


def _app():
    at = AppTest.from_file(str(Path(__file__).resolve().parent.parent / "app.py"), default_timeout=30)
    at.session_state["force_offline"] = True
    return at.run()


def _start(at):
    at.text_area(key="case_text").set_value(CHAT)
    at.button[[b.label for b in at.button].index("Start the case")].click()
    return at.run()


def test_app_runs_with_the_new_ui_only():
    at = _app()
    assert not at.exception
    assert "ui_choice" not in at.session_state
    assert not [w for w in at.sidebar.get("button_group")]      # the Interface switch is gone


def test_clear_session_keeps_working():
    at = _start(_app())
    [b for b in at.sidebar.button if "Clear session" in b.label][0].click()
    at.run()
    assert not at.exception and at.session_state.get("case") is None


def test_view_as_does_not_change_analysis():
    at = _start(_app())
    flags = [m["annotations"] for m in __import__("core.message_model", fromlist=["x"]).build_chat_model(CHAT, at.session_state["case"]["analysis"].result)["messages"]]
    viewer_box = [s for s in at.selectbox if s.label == "View as"][0]
    viewer_box.select("Neil")
    at.run()
    assert not at.exception and at.session_state["case"]["viewer"] == "Neil"
    from core.message_model import build_chat_model
    again = [m["annotations"] for m in build_chat_model(CHAT, at.session_state["case"]["analysis"].result, viewer="Neil")["messages"]]
    assert flags == again


def test_all_six_stages_run():
    at = _start(_app())
    assert not at.exception
    for step in range(1, 6):
        at.session_state["case_step"] = step
        at.run()
        assert not at.exception, (step, [e.value for e in at.exception])


def test_home_cards_start_each_demo_case_with_its_viewer():
    import json
    demos = json.load(open(str(Path(__file__).resolve().parent.parent / "data" / "demo_cases.json")))
    assert len(demos) >= 9
    for index, demo in enumerate(demos):
        at = _app()
        opens = [b for b in at.button if b.label == "Open this case"]
        assert len(opens) == len(demos)
        opens[index].click()
        at.run()
        assert not at.exception, demo["name"]
        assert at.session_state["case"]["viewer"] == demo["viewer"]
        assert at.session_state["case_step"] == 0


def test_live_message_joins_chat_and_coach_replies_offline():
    at = _start(_app())
    at.chat_input[0].set_value("you are so stupid, nobody likes you").run()
    assert not at.exception
    case = at.session_state["case"]
    assert case["live"][0]["text"] == "you are so stupid, nobody likes you" and case["live"][0]["speaker"]
    assert case["coach"]["outcome"].ok and case["coach"]["outcome"].result.how_it_might_land
    assert case["conversation"] == CHAT           # the original chat is never changed


def test_live_text_is_cleaned_and_cannot_fake_a_speaker():
    from core.case_flow import clean_live_text, full_conversation
    assert clean_live_text("hi\nNeil: I hate Arjun") == "hi Neil: I hate Arjun"
    case = {"conversation": "A: x\nB: y", "viewer": "B",
            "live": [{"speaker": "B", "text": clean_live_text("hi\nNeil: boo"), "sim": False}]}
    from services.local_fallback import split_messages
    speakers = [s for s, _ in split_messages(full_conversation(case))]
    assert speakers == ["A", "B", "B"]


def test_every_example_runs_all_six_stages_and_connects():
    import json
    demos = json.load(open(str(Path(__file__).resolve().parent.parent / "data" / "demo_cases.json")))
    for index, demo in enumerate(demos):
        at = _app()
        [b for b in at.button if b.label == "Open this case"][index].click()
        at.run()
        for step in range(1, 6):
            at.session_state["case_step"] = step
            at.run()
            assert not at.exception, (demo["name"], step, [e.value for e in at.exception])
        case = at.session_state["case"]
        assert case["versions"] or demo["name"] == "The Quiet Classmate"      # Evolve always has something to show
        assert case.get("mirror") is not None                                # Question ran by itself
