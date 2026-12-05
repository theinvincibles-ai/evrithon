# Test results (real runs, 2026-12-05, after the New UI (iPhone) redesign)

Environment: Python 3.13, Streamlit 1.68, google-genai 3.7. No Gemini key was available in the test environment.

## Automated tests
Command: `python -m pytest tests`
Result: **194 passed, 0 failed** (the original 145 are unchanged; 49 are new, see below).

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
| test_message_model.py | 12 | Chat order and speakers, real vs illustrative times, grouping, default "View as", chips on the right messages, "ok lol" is not support, viewer never changes the analysis, typed-message findings, common unkind phrases |
| test_iphone_chat.py | 6 | Chips only in analysis mode, script/HTML injection escaped (text, speaker, group name), nothing hardcoded, screen-reader roles, selected message |
| test_ui_switch.py | 8 | New UI default; switching UIs keeps the case and step; all six stages run in both UIs; home cards start each demo with its viewer; live message joins the chat and the coach replies; typed text cannot fake a speaker |
| test_case_story.py | 8 | Nine examples (four with rumours); people found are really in the chat and the sender is never the viewer; retellings are stable and quote the original; Evolve mode per example; real names in the story; stage-to-stage notes; both sides come from the chat |
| test_coach.py | 8 | AI coach answer used for "how it might land"; offline coach flags hurtful words and says why it was offline; unsafe AI text filtered; the typed message (not a pretend reply) is judged; simulation explainer, reply review and summary use the AI when available; busy AI retried; AI health check without a key |
| test_classmate_sim.py | 6 | Replies only from people in the chat and never the student; offline replies labelled "not AI"; unsafe/unknown/too-long AI replies dropped; none when danger words typed; none when nobody can reply |

Bugs found and fixed by these tests: output filter missed "is clearly depressed"; evidence quotes were being wrongly blanked by the filter; story edits in the simulator were path-dependent (now per forwarder).

## Browser click-through (real Chromium against the running app, offline mode)
- **Case Studio:** 26 checks, **26 passed**. Start screen, example loading, all six steps in order, signals found, simulation choice changes the result, rumour versions carried over, both mirror accounts pre-filled, honest offline label, rewrite before/after, scenario outcome, report cards and download button, "Start a new case" resets. All three demo cases run start-to-finish with no exception.
- **Toolbox:** 21 checks, **21 passed**. Every tool's main buttons, empty input handling, danger-word message, injection warning, ripple action, scenario, Clear session.
No page showed an exception.

## NOT tested yet
- Live Gemini responses with a real key (see docs/DEPLOY.md step 7).
- Deployment on Streamlit Cloud.
- Accuracy of AI or offline detection: **no accuracy figure is claimed**; the 30-scenario dataset checks expected behaviour only.


## New UI browser checks (real Chromium, offline mode, 2026-12-05)
- Full six-stage journey for all three demo cases at 1440 and 1280 px, and for the Trip Group at 768 and 390 px: no exceptions, no horizontal overflow.
- All five Toolbox pages (New UI) with their example and main button, at 1280 and 390 px: no exceptions, no overflow.
- Keyboard only: Tab reaches "Open this case", Enter opens it, Tab reaches the message box, typing and Enter sends a message.
- Classic UI vs the saved baseline screenshots: the five Toolbox screens match pixel for pixel in the main area; the Case Studio screens differ only by the new sidebar "Interface" switch.
- Switching New UI and Classic UI back and forth keeps the case.

- Reworked stages: all nine examples through all six stages at 1440 px, and two at 390 px: app name bar present, a "From the last stage" strip on every stage, no exceptions, no overflow.

## Not tested
Live Gemini with a real key (including the coach and classmate replies) and the Streamlit Community Cloud deploy.
A full screen-reader pass and an automated contrast audit were also not run.
