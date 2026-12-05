"""
scripts/evaluate_accuracy.py - Writes an accuracy report. Run from the project folder:
    python scripts/evaluate_accuracy.py            # live Gemini (needs GEMINI_API_KEY in your environment)
    python scripts/evaluate_accuracy.py --offline  # the offline word rules only
(The same check is a button in the app sidebar, which needs no setup.)
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core.accuracy import report_markdown, run_accuracy  # noqa: E402
from services.llm_provider import get_provider  # noqa: E402


def main():
    offline = "--offline" in sys.argv
    provider = None if offline else get_provider()
    if provider is None and not offline:
        print("No Gemini key found. Set GEMINI_API_KEY, or run with --offline.")
        return 1
    text = report_markdown(run_accuracy(provider), live=provider is not None)
    name = "ACCURACY_REPORT.md" if provider else "ACCURACY_REPORT_OFFLINE.md"
    (ROOT / "docs" / name).write_text(text, encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
