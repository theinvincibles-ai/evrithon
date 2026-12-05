"""The Learn more pages run, say the key things, and never invent anything."""
from pathlib import Path

from streamlit.testing.v1 import AppTest


def _run(name):
    root = str(Path(__file__).resolve().parent.parent)
    code = f"import sys\nsys.path.insert(0, {root!r})\nimport views_new.info as page\npage.{name}()"
    return AppTest.from_string(code, default_timeout=30).run()


def _text(at):
    parts = [e.value for e in at.markdown] + [e.value for e in at.title] + [e.value for e in at.subheader] + [e.value for e in at.error] + [e.value for e in at.info] + [e.value for e in at.caption]
    return " ".join(str(p) for p in parts)


def test_every_info_page_runs_without_error():
    for name in ("about", "how_to", "safety", "support"):
        at = _run(name)
        assert not at.exception, (name, [e.value for e in at.exception])


def test_about_has_vision_and_mission():
    text = _text(_run("about"))
    assert "Vision" in text and "Mission" in text and "SparkX" in text


def test_support_shows_the_emergency_number_and_not_a_crisis_service_note():
    at = _run("support")
    assert "112" in _text(at)
    tables = [t.value for t in at.table]
    assert any("1098" in str(t.to_string()) for t in tables)


def test_safety_page_is_honest_about_limits():
    text = _text(_run("safety"))
    assert "Where it can be wrong" in text and "not a crisis service" in text.lower()


def test_no_made_up_contact_details_on_any_page():
    import re
    for name in ("about", "how_to", "safety", "support"):
        text = _text(_run(name))
        assert not re.search(r"@\w+\.\w+", text), name
        assert "team" not in [s.value.lower() for s in _run(name).subheader]
