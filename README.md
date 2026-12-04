# 🌊 Evrithon

**See the impact. Trace the spread. Choose a better response.**
A Generative-AI digital-safety and emotional-wellbeing app for students.
Built for SparkX National AI Challenge 2026-27, Junior category, theme **J2 - KindSpace**.

## What it does (five modules)

| Module | What you can do | Who does the work |
|---|---|---|
| 🔍 Context Intelligence | Paste a chat; see possible signs of hurtful messages, exclusion, rumours or distress, with evidence, missing context and kind next steps | Gemini AI (or labelled offline rules) |
| 🌊 Ripple Simulator | Watch a message spread through a pretend class network; change your choice and the settings | Python + NetworkX rules (**no AI**) |
| 🧬 Rumour Mutation Tracker | Enter 3+ versions of a rumour; see what was added, removed, exaggerated, made more certain | Python comparison + AI explanation |
| 🪞 AI Integrity Mirror | Ask the AI the same question about two opposite stories; compare its answers | Gemini AI + code comparison |
| 💛 Empathy & Repair Studio | Kinder rewrites, perspective questions, "what would you do?" stories | Gemini AI + practice stories |

Safety code (hiding personal info, spotting danger words, blocking unsafe AI text) runs on every request, even offline.

## Run it on your laptop

```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env        # then put your Gemini key in .env (optional - without it the app runs in offline mode)
streamlit run app.py
```

## Run the tests

```bash
pip install -r requirements-dev.txt
python -m pytest tests
```

## Put it online (so the demo needs no laptop setup)

See [docs/DEPLOY.md](docs/DEPLOY.md).

## More documents

- [docs/WALKTHROUGH.md](docs/WALKTHROUGH.md) - every file explained in plain language (read this before presenting!)
- [docs/DEMO_SCRIPT.md](docs/DEMO_SCRIPT.md) - 4-minute demo, presentation and video outline
- [docs/TEST_RESULTS.md](docs/TEST_RESULTS.md) - real test results
- [docs/KNOWN_LIMITATIONS.md](docs/KNOWN_LIMITATIONS.md) - honest limits
- [COMPETITION_REQUIREMENTS.md](COMPETITION_REQUIREMENTS.md) and [BOM.md](BOM.md)

*The name Evrithon (pronounced EV-ri-thon) is our own invention: it stands for evolution, reflection, intelligence, trust, humanity, originality and network. It is not a dictionary word.*
