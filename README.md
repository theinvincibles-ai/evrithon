# 🌊 Evrithon

**See the impact. Trace the spread. Choose a better response.**
A Generative-AI digital-safety and emotional-wellbeing app for students.
Built for SparkX National AI Challenge 2026-27, Junior category, theme **J2 - KindSpace**.

## What it does

**Case Studio (the main experience).** Bring one conversation and follow it through five steps. Each step uses what the step before found, then a case report pulls it together:

1. **Understand** - possible signs (exclusion, rumour, hurtful words, distress) with evidence and what we can't know
2. **Trace** - the Ripple Simulator, set up automatically from those signs; pick your action and watch the spread
3. **Evolve** - the rumour found in the chat becomes the versions the Rumour Mutation Tracker compares
4. **Question** - the two sides of the chat become two accounts for the AI Integrity Mirror experiment
5. **Repair** - the hurtful messages are rewritten kindly, then you practise a matching "what would you do?" story
6. **Report** - one card: what we saw, how far it could spread (before vs. after a better plan), a better response, downloadable

**Toolbox (explore mode).** The same five engines, each on its own with your own text.

| Engine | Who does the work |
|---|---|
| Context Intelligence | Gemini AI (or labelled offline rules) |
| Ripple Simulator | Python + NetworkX rules (**no AI**) |
| Rumour Mutation Tracker | Python comparison + AI explanation |
| AI Integrity Mirror | Gemini AI + code comparison |
| Empathy & Repair Studio | Gemini AI + practice stories |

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

- [docs/NEW_UI.md](docs/NEW_UI.md) - the New UI (iPhone chat) and the Classic UI, and how they share one set of logic
- [docs/WALKTHROUGH.md](docs/WALKTHROUGH.md) - every file explained in plain language (read this before presenting!)
- [docs/DEMO_SCRIPT.md](docs/DEMO_SCRIPT.md) - 4-minute demo, presentation and video outline
- [docs/TEST_RESULTS.md](docs/TEST_RESULTS.md) - real test results
- [docs/KNOWN_LIMITATIONS.md](docs/KNOWN_LIMITATIONS.md) - honest limits
- [COMPETITION_REQUIREMENTS.md](COMPETITION_REQUIREMENTS.md) and [BOM.md](BOM.md)

*The name Evrithon (pronounced EV-ri-thon) is our own invention: it stands for evolution, reflection, intelligence, trust, humanity, originality and network. It is not a dictionary word.*
