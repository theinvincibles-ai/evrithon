"""
engines/screenshot_reader.py - Turns a screenshot of a chat into text lines, using Gemini's vision.

The text is put in the box for the student to check and edit BEFORE anything is analysed.
Needs live AI. Offline mode cannot read pictures, and says so honestly.
"""

from safety.privacy import redact

MAX_BYTES = 4 * 1024 * 1024
MAX_CHARS = 3000

TASK = """This picture is a screenshot of a chat made up for a school lesson on digital safety.
Copy the messages as plain text, one per line, in this format:  Name: message
- Use the names shown. If a name is a phone number or an email, write "Someone" instead.
- Keep Hinglish or other languages exactly as written.
- Copy only the words in the chat. Do not describe the picture. Do not add anything.
- If the picture is not a chat, reply with exactly: NOT A CHAT"""


def detect_type(data):
    """Look at the first bytes of the file, not its name, so a renamed file cannot sneak through."""
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return "image/png"
    if data[:3] == b"\xff\xd8\xff":
        return "image/jpeg"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    return None


def read_screenshot(data, provider):
    """Returns (text, error). Exactly one of them is empty."""
    if provider is None:
        return "", "Reading a screenshot needs live AI, and AI is off right now (offline mode or no key). Type or paste the messages instead."
    if not data or len(data) > MAX_BYTES:
        return "", "That picture is too big. Please use one under 4 MB."
    mime = detect_type(data)
    if mime is None:
        return "", "Please upload a PNG, JPG or WEBP picture."
    try:
        text = provider.read_image(TASK, data, mime)
    except Exception as error:
        return "", getattr(error, "friendly", "The AI could not read that picture. Please type the messages instead.")
    text = (text or "").strip()
    if not text or text.upper().startswith("NOT A CHAT"):
        return "", "That does not look like a chat. Try a clearer screenshot, or type the messages."
    return redact(text[:MAX_CHARS]), ""
