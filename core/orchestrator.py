"""
core/orchestrator.py - The "traffic controller" used by every module.

For each request it:
  1. Checks the input (input_guard) and looks for danger signs (escalation).
  2. Tries the live AI (if there is a key).
  3. If the AI fails, uses the OFFLINE rule-based version instead - and labels it clearly.
  4. Runs the safety filter (output_guard) on whatever will be shown.
It returns one Outcome object so every page can display results the same way.
"""

from dataclasses import dataclass, field
from typing import Any

from safety.escalation import check_escalation
from safety.input_guard import check_input
from safety.output_guard import clean_model
from services.llm_provider import ProviderError

SOURCE_AI = "ai"
SOURCE_OFFLINE = "offline"


@dataclass
class Outcome:
    ok: bool
    result: Any = None
    source: str = ""                 # "ai" or "offline"
    model: str = ""                  # which AI model answered (if AI)
    message: str = ""                # error message when ok is False
    warnings: list = field(default_factory=list)
    escalation: dict = field(default_factory=dict)
    safety_problems: list = field(default_factory=list)
    ai_error: str = ""               # why we fell back to offline (if we did)


def run(texts, ai_function, offline_function, provider, max_chars=None):
    """
    texts: dict of {name: text} the user typed (each is checked)
    ai_function(provider, clean_texts) -> Pydantic object
    offline_function(clean_texts) -> Pydantic object
    """
    clean, warnings, all_text = {}, [], []
    for name, text in texts.items():
        guard = check_input(text, max_chars=max_chars) if max_chars else check_input(text)
        if not guard.ok:
            return Outcome(ok=False, message=f"{name}: {guard.message}")
        clean[name] = guard.clean_text
        warnings.extend(w for w in guard.warnings if w not in warnings)
        all_text.append(guard.clean_text)

    escalation = check_escalation("\n".join(all_text))

    result, source, model, ai_error = None, SOURCE_OFFLINE, "", ""
    if provider is not None:
        try:
            result = ai_function(provider, clean)
            source, model = SOURCE_AI, provider.model_used
        except ProviderError as error:
            # Never hide WHY the AI was not used: add the short technical reason (it never contains the key).
            ai_error = error.friendly + (f" Technical reason: {error.detail}" if error.detail else "")
        except Exception as error:  # anything unexpected: never crash the app
            ai_error = f"Unexpected AI problem ({type(error).__name__}: {str(error)[:200]})."
    else:
        ai_error = "No Gemini API key is set, so Evrithon is in offline mode."

    if result is None:
        result = offline_function(clean)

    result, problems = clean_model(result, "\n".join(all_text))
    return Outcome(ok=True, result=result, source=source, model=model, warnings=warnings,
                   escalation=escalation, safety_problems=problems, ai_error=ai_error)
