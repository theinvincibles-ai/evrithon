"""Tests for views/iphone_chat.py (safe HTML for the phone)."""
from core.message_model import build_chat_model
from views.iphone_chat import render_iphone_chat

CHAT = "Kabir: hello\nNeil: don't add Arjun, he's so annoying\nIsha: are you ok?"


def test_chips_only_in_analysis_mode():
    model = build_chat_model(CHAT)
    assert "<span class=\"evp-chip" not in render_iphone_chat(model, analysis_mode=False)
    assert "<span class=\"evp-chip" in render_iphone_chat(model, analysis_mode=True)


def test_injection_is_escaped():
    payload = "Eve: <script>alert(1)</script><img src=x onerror=alert(2)>\nBob: \"><b>hi</b>"
    html = render_iphone_chat(build_chat_model(payload), analysis_mode=True)
    assert "<script" not in html and "<img" not in html and "<b>hi" not in html
    assert "&lt;script&gt;" in html


def test_injection_in_speaker_and_group_name():
    model = build_chat_model("<i>X</i>: hi\nY: yo", group_name="<script>x</script>")
    html = render_iphone_chat(model)
    assert "<script" not in html and "<i>X" not in html


def test_renders_whatever_chat_is_given():
    html = render_iphone_chat(build_chat_model("Zed: purple elephants\nQui: indeed"))
    assert "purple elephants" in html and "Arjun" not in html and "Neil" not in html


def test_accessibility_roles_and_caption():
    html = render_iphone_chat(build_chat_model(CHAT))
    assert 'role="log"' in html
    assert "illustrative" in html.lower()


def test_selected_message_marked():
    html = render_iphone_chat(build_chat_model(CHAT, selected=1))
    assert 'aria-current' in html
