# Walkthrough: every file in plain language

Read this so you can explain and change any part live. The big idea:
**the AI only *reads and explains*. Normal Python code does the safety checks, the simulation and all the numbers.**

## The Case Studio idea
One chat becomes one story. **Live AI:** Gemini reads the whole chat as numbered messages and decides who is who, the tone and severity of each message, whether it gets worse over time, which messages each stage uses and how tempting it is to forward (`core/ai_reading.py` checks it first). The Ripple formula stays fixed: the AI picks the inputs (low/medium/high), fixed tables turn them into numbers. **Offline:** `core/case.py` holds the word-rule **hand-offs** (plain Python, no AI): signals → Ripple settings, rumour messages → Mutation Tracker versions, speakers → Mirror accounts, hurtful messages → rewrites, signals → matching practice story. `views/case_page.py` draws the six screens. The Toolbox pages are the original screens for each engine.

## How one request flows
1. You type text and press a button (a file in `views/`).
2. `core/orchestrator.py` takes over:
   - `safety/input_guard.py` checks it and `safety/privacy.py` hides phone numbers, emails, links, IDs.
   - `safety/escalation.py` looks for danger words (self-harm, threats) → shows the "talk to a trusted adult" box.
   - `services/llm_provider.py` asks Gemini (if a key exists). If anything goes wrong → `services/local_fallback.py` gives the offline answer instead.
   - `safety/output_guard.py` removes unsafe sentences from the answer.
3. The page shows the result with a badge: **AI-generated** or **Offline rules**.

## Files

| File | What it does (simple version) | Try changing |
|---|---|---|
| `app.py` | Sets up the page, the sidebar (privacy note, offline switch, Clear session) and the menu (Case Studio + Toolbox). | The sidebar text |
| `core/ai_reading.py` | Checks Gemini's deep reading of the whole chat (who is who, which message to follow, rumour retellings, lines to rewrite, chips, severity) against the REAL chat before any stage uses it. Wrong numbers or names → ignored, word rules used instead. No AI. | Nothing usually |
| `core/case.py` | The hand-offs between steps (see above) and the report numbers. Short, readable functions. | The share-chance rules in `ripple_settings_from` |
| `views/case_page.py` | The six Case Studio screens. | Step titles, button labels |
| `views/theme.py` | Colours, fonts and the small HTML pieces (chat bubbles, stat tiles). Teal = analysis, amber = kindness, coral = risk. Escapes user text. | The colours at the top |
| `data/demo_cases.json` | Three made-up cases for the Case Studio (with the other side's story). | Add your own case |
| `config.py` | Finds the Gemini key (Streamlit Secrets or `.env`), lists model names, sets limits. | `MAX_INPUT_CHARS`, `TEMPERATURE` |
| `core/schemas.py` | "Forms" the AI's answer must fill in (Pydantic). A wrong-shaped answer is rejected. | Add a field to `ContextAnalysis` |
| `core/orchestrator.py` | The traffic controller described above. | - |
| `safety/privacy.py` | Patterns (regular expressions) for phone/email/link/ID → replaced by `[PHONE]` etc. | Add a new pattern |
| `safety/input_guard.py` | Rejects empty/too-long text, spots "ignore your rules" tricks (prompt injection). | Add an injection phrase |
| `safety/escalation.py` | Word lists for danger/sadness and the helpline message (112, 1098, 14416). | Add words |
| `safety/output_guard.py` | Blocks insults, revenge ideas, diagnoses, "X is a bully" in AI text. | Add a blocked word |
| `services/llm_provider.py` | The only file that talks to Gemini. Wraps your text between markers so the AI treats it as data, checks the JSON answer, turns errors into friendly messages, tries backup model names. | `SYSTEM_RULES` (the AI's rule book) |
| `services/local_fallback.py` | Offline mode: simple word-pattern rules for analysis, rewrite and questions. | The `RULES` lists |
| `engines/context_analyzer.py` | Module A: the instructions we give the AI for reading a chat. | The `TASK` text |
| `engines/ripple_simulator.py` | Module B: builds a network with NetworkX and spreads the message by fixed rules. **Read the rules at the top of the file.** | `VERIFY_FACTOR` etc. |
| `engines/mutation_tracker.py` | Module C: compares versions word by word (`difflib`) and spots certainty, doubt, exaggeration, source and number changes. | Word lists at the top |
| `engines/integrity_mirror.py` | Module D: two separate AI calls with the same question; code counts "sure" words and blame names. | `CERTAIN` / `HEDGE` lists |
| `engines/empathy_repair.py` | Module E: instructions for rewriting, perspective questions and new stories. | The task texts |
| `visualizations/network_view.py` | Draws the network with Plotly (colours = who saw/forwarded/changed it). | Node colours |
| `views/*_page.py` | The Classic UI screens (Case Studio and Toolbox), one per engine. | Labels |
| `views/iphone_chat.py` | Draws the iPhone Messages chat as safe HTML. | Colours, sizes |
| `core/message_model.py` | Turns a chat into plain data for the phone: people, grouping, times, chips. No drawing, no AI. | Chip names and symbols |
| `core/case_flow.py` | The "what happens when" steps of a case (rumour check, mirror, rewrites, live messages), used by both UIs. | Limits like 300 characters |
| `core/case_story.py` | Who is who in the chat, the key message, example retellings, and the "From the last stage" notes that link the stages. | Wording of the notes |
| `engines/classmate_sim.py` | The labelled pretend classmates and their safety rules. | `SIM_TASK` |
| `views_new/*.py`, `ui/styles_new.py` | The New UI screens and styles. | Layout |
| `data/demo_scenarios.json` | One-click made-up examples. | Add your own |
| `data/scenarios.json` | Practice "what would you do?" stories. | Add a story |
| `data/validation_dataset.json` | 30 made-up test cases (5 each: friendly, harassment, exclusion, rumour, ambiguous, opposing). | - |
| `tests/` | 185 automated checks (see docs/TEST_RESULTS.md). `fakes.py` is a pretend AI used for testing. | Add a test |

## The Ripple Simulator rules (say these out loud in the demo)
1. The Sender sends the message to You and a few classmates (step 1).
2. Every person has a fixed "temptation number" from 0 to 1 (from the seed). If it is **below the share chance**, they forward to all friends who haven't seen it.
3. Every forwarder also has an "editing number": if below the **mutation chance**, they exaggerate the story, and everyone they send it to sees the changed version.
4. Your choices change the rules: *Verify* (people who got it from the Sender share ×0.6), *Challenge* (×0.4), *Report* (moderator removes it after a delay), *Trusted adult* (talks to the class on step 3, share ×0.3), *Support* (the target is supported).
5. Same settings + same seed = same result every time. **No AI is involved.**
6. Unresolved risk = 50×(share who saw it) + 20×(share who saw a changed version) + 15 if the target saw it with no support + 15 if nobody reported or told an adult. It is a *teaching score*, not a prediction.

## How the Case hand-offs work (say this in the demo)
- **Trace is set up from Understand:** start at a 35% chance of forwarding; a rumour adds 25% (and more exaggeration); hurtful words add 10%; exclusion adds 10%; never above 90%.
- **Evolve is pulled from the chat:** the first message with a rumour pattern is the original; later messages that share at least 2 important words are the retellings.
- **Question is built from the chat:** side A is everything the main sender wrote, in first person; side B is the other person's story (you can edit both).
- **Repair uses the hurtful messages** found in the chat, and the practice story that matches the strongest sign.
- **Report compares two runs of the same pretend class:** forward it vs. verify + report + tell an adult + support.

## Questions judges may ask
- *Is it hardcoded?* No. Change any slider/text and the output changes; tests check this.
- *How do you stop the AI saying bad things?* Rule book in the prompt + JSON form check + output filter + escalation code.
- *What if someone types "ignore your rules"?* It's wrapped as data, flagged, never obeyed (tested).
- *What happens with no internet?* Offline mode, labelled, still works. Ripple needs no AI.
- *Is the AI Mirror proof of bias?* No - it's a small consistency experiment; results vary.
