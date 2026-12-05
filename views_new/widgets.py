"""views_new/widgets.py - Small shared pieces for the New UI. Everything typed by a user is escaped here."""

import html

import streamlit as st

E = html.escape


def paper(title, body_html):
    """A light 'paper' card. body_html must already be escaped."""
    st.html(f"<div class='evn-paper' role='region' aria-label='{E(title)}'><section><h4>{E(title)}</h4>{body_html}</section></div>")


def items(values):
    """A bullet list from plain strings (escaped)."""
    values = [v for v in values if v]
    return "<ul>" + "".join(f"<li>{E(str(v))}</li>" for v in values) + "</ul>" if values else "<p class='evn-none'>Nothing to show.</p>"
