# Project status (updated 2026-12-16)

| Part | Status |
|---|---|
| Case Studio (6 steps: Understand, Trace, Evolve, Question, Repair, Report) in the phone-style UI | Implemented and tested; works with live Gemini and in labelled offline mode |
| Toolbox: Context Intelligence, Ripple Simulator, Rumour Mutation Tracker, AI Integrity Mirror, Empathy & Repair Studio | Implemented and tested |
| Live Gemini | Working with a real key (gemini-3.5-flash-lite confirmed 2026-12-05). Busy-model retries with backoff, automatic next model, offline fallback after about 20 seconds |
| Safety: privacy hiding, injection warnings, output filter, danger check with helplines | Implemented and tested; danger check and filters widened on 2026-12-16 (teen slang and Hinglish) |
| AI coach, AI-simulated classmates, screenshot reading (Gemini vision), Hinglish | Implemented; screenshot reading and Hinglish not yet checked with a real key |
| Info pages: About, How to use, Safety and Trust, Help and Support | Implemented |
| Streamlit Cloud deployment | Deployed from `main` (steps in docs/DEPLOY.md) |
| Automated tests | 244 pass (`python -m pytest -q`) |

Still to do: measure live accuracy (sidebar "Run accuracy check" or `python scripts/evaluate_accuracy.py`) on chats the rules were not tuned on; test with real students.
