"""
config.py - All the app's settings live here, in one place.

The most important setting is the Gemini API key. We NEVER write the key
inside the code. Instead we look for it in two safe places:
  1. Streamlit "Secrets" (used when the app runs on Streamlit Cloud)
  2. An environment variable called GEMINI_API_KEY (used on a laptop, e.g. from a .env file)
If neither has a key, the app still works in a clearly labelled OFFLINE mode.
"""

import os

APP_NAME = "Evrithon"
TAGLINE = "See the impact. Trace the spread. Choose a better response."

# Which Gemini model to try first. You can change it without touching code by
# adding GEMINI_MODEL to Streamlit Secrets. If a model name stops working,
# the app automatically tries the next one in this list.
# Current stable names (checked Dec 2026 on ai.google.dev/gemini-api/docs/models). Gemini 2.5 models are closed
# to new users, so they are not in the list.
DEFAULT_MODELS = ["gemini-3.5-flash-lite", "gemini-3.8-flash", "gemini-3.6-flash", "gemini-3.1-flash-lite"]

# Generation settings. A low temperature means the AI's answers vary less.
TEMPERATURE = 0.2
TIMEOUT_SECONDS = 25   # one AI call stops after this many seconds (keeps a live demo moving)

# Safety limit: we refuse very long inputs (keeps things fast and private).
MAX_INPUT_CHARS = 4000


def _read_secret(name):
    """Look for a setting in Streamlit Secrets first, then in environment variables."""
    try:
        import streamlit as st
        if name in st.secrets:
            return str(st.secrets[name]).strip()
    except Exception:
        # No secrets file (normal on a laptop). That's fine.
        pass
    # Load a local .env file if python-dotenv is installed (optional).
    try:
        from dotenv import load_dotenv
        load_dotenv()
    except Exception:
        pass
    return os.environ.get(name, "").strip()


def get_api_key():
    """Return the Gemini API key, or an empty string if there isn't one."""
    return _read_secret("GEMINI_API_KEY")


def get_model_list():
    """Return the list of model names to try, in order."""
    chosen = _read_secret("GEMINI_MODEL")
    models = list(DEFAULT_MODELS)
    if chosen:
        models = [chosen] + [m for m in models if m != chosen]
    return models
