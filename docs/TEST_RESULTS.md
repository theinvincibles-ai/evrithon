# Test results (real runs, 2026-12-04, after the Case Studio redesign)

Environment: Python 3.13, Streamlit 1.68, google-genai 3.7. No Gemini key was available in the test environment.

## Automated tests
Command: `python -m pytest tests`
Result: **145 passed, 0 failed**.

| File | Tests | Covers |
|---|---|---|
| test_context.py | 36 | 30-scenario dataset shape; harmless not flagged; harassment/exclusion found; ambiguous not called bullying; repetition only with evidence; AI path labelled; injection stays inside markers; private details never reach the AI; timeout/rate-limit/auth/malformed/wrong-type AI output → safe offline fallback; unsafe AI text filtered |
| test_ripple.py | 21 | Same seed same result; reproducible network; all roles; every choice's rules; interventions never increase exposure (40 seeds) and lower risk on average (60 seeds); settings clamped; changing inputs changes outputs; bad action rejected |
| test_mutations.py | 18 | Added certainty / removed doubt / exaggeration / minimising / source / number / meaning flip / pressure; whole-word matching; HTML escaped; 3+ versions; the 5 rumour scenarios become more certain; offline explanation never says true/false |
| test_provider.py | 16 | Missing key; error classification; model-name fallback; rate limit; bad key stops early; empty reply; JSON extraction; user text cannot break out of markers |
| test_integrity.py | 10 | Two isolated runs: same system rules, same question text, same temperature; run A never sees B's account; offline honest; mid-run failure fallback; dataset gives disputed points |
| test_empathy.py | 11 | Rewrites safe; kind text untouched; unsafe AI rewrite blocked; scenarios valid with helpful and harmful options; bad AI scenario → fallback |
| test_safety.py | 10 | Privacy hiding; empty/long input; injection detected not obeyed; escalation levels; output filter; real-quote evidence rule |
| test_case.py | 15 | Case hand-offs: signals → simulation setup (values and ordering), rumour versions pulled from the chat, target name, main sender and account, messages to repair, matching practice story, chat colouring, better plan lowers risk for all 3 demo cases, report numbers and download text, full offline pipeline for each demo case, user text escaped in HTML |
| test_end_to_end.py | 8 | All five modules offline; raw text never logged or printed; nothing written to disk; no print/logging/file-write code; no key-like text in repo; simulation has no AI dependency |

Bugs found and fixed by these tests: output filter missed "is clearly depressed"; evidence quotes were being wrongly blanked by the filter; story edits in the simulator were path-dependent (now per forwarder).

## Browser click-through (real Chromium against the running app, offline mode)
- **Case Studio:** 26 checks, **26 passed**. Start screen, example loading, all six steps in order, signals found, simulation choice changes the result, rumour versions carried over, both mirror accounts pre-filled, honest offline label, rewrite before/after, scenario outcome, report cards and download button, "Start a new case" resets. All three demo cases run start-to-finish with no exception.
- **Toolbox:** 21 checks, **21 passed**. Every tool's main buttons, empty input handling, danger-word message, injection warning, ripple action, scenario, Clear session.
No page showed an exception.

## NOT tested yet
- Live Gemini responses with a real key (see docs/DEPLOY.md step 7).
- Deployment on Streamlit Cloud.
- Accuracy of AI or offline detection: **no accuracy figure is claimed**; the 30-scenario dataset checks expected behaviour only.
