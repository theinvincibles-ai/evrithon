# The interface (New UI is now the only interface)

> Update: the sidebar switch and the Classic UI screens were removed from the app. The old `views/*_page.py` files stay only because the New UI reuses their helpers. Everything below about "Classic" is history.

Evrithon has **one set of logic and two ways to look at it**. The sidebar switch "Interface" changes only the look.
Your case (chat, results, choices) stays when you switch.

| | New UI (default) | Classic UI |
|---|---|---|
| Look | iPhone Messages chat, light "paper" evidence panels | The original dark cards |
| Screens | `views_new/` | `views/` (unchanged from the first redesign) |
| Shared logic | `core/case.py`, `core/case_flow.py`, `engines/`, `safety/`, `services/` | same |

## What the New UI adds
- **iPhone chat** (`views/iphone_chat.py`): the conversation drawn like Messages. Built from plain data made by
  `core/message_model.py`. All text is escaped; the phone adds no scripts.
- **View as:** choose whose messages are blue. This only changes the picture, never the messages or the analysis.
- **Analysis toggle:** warning/support chips (each with a symbol *and* words) can be switched off.
- **Evidence panel:** Observed evidence, Possible interpretations, Missing context, What cannot be concluded, Next steps.
- **Practice chat:** type a message in the phone. It is read on its own, chips appear on it, and Evrithon the
  coach says how it might land and offers a kinder version.
- **Pretend classmates (optional switch):** one or two classmates already in the chat may reply. They are
  always labelled ("AI-simulated" or "Practice reply (fixed, not AI)"), stay kind or neutral, pass the safety
  filter, never speak as you, and are skipped when danger words are typed. Code: `engines/classmate_sim.py`.

## How the stages connect
All six stages follow the same people and the same key message (`core/case_story.py`). Each stage starts with a
"From the last stage" strip.
- **Understand** finds the signals, the sender and the person it is about, from the chat itself.
- **Trace** uses those names and signals to set up the pretend class, and shows the story step by step.
- **Evolve** follows the real retellings in the chat. If there are none, it shows how the key message *could* be
  retold (labelled as an example). If someone seems to need support, it compares the helpful and hurtful replies
  in the chat instead of retelling their feelings.
- **Question** builds Side A and Side B from the chat and runs the AI comparison automatically.
- **Repair** rewrites the hurtful messages found in Understand. **Report** pulls everything together.

There are nine made-up examples, four of them with rumours.

## Where the AI is used
Every page that explains something uses the AI when a key is available, and says clearly when it did not:
Understand (analysis), the typed-message coach (how it might land + kinder version), pretend classmates, Trace and
Ripple (plain-language explanation of the numbers; the numbers themselves are fixed rules), Evolve (explanation, and the
help/hurt review of replies), Question (the two-sided AI experiment), Repair (rewrites), Report (short summary),
Context Intelligence, Rumour Tracker, AI Mirror and Empathy. Busy AI answers are retried automatically. The sidebar button
"Test AI connection" makes one tiny call and shows the exact reason if it fails. Offline pages say "AI not used here: <reason>".

## Honest notes
- Times on the phone are **illustrative** unless a line starts with a real time like `[4:12 PM] Neil: hello`.
  They are never used as evidence.
- The chips come from the analysis evidence (AI or offline rules) and from fixed word rules. Fixed rules cannot
  catch every unkind message; no chip does not mean "fine".
- The pretend classmates are made up. They are not real people and not a prediction of how real people react.

## Your typed message flows through every stage
When you type a message in the phone, the whole case is analysed again on "original chat + what you typed" (pretend classmate replies are left out). If the coach finds your message worrying, Trace, Evolve, Question, Repair and the Report all follow it: you become the sender, the person you replied to is the target, and it is the message that is retold, tested and rewritten kindly. Tests: `tests/test_typed_flows_through.py`.

## Learn more pages
The sidebar menu has three groups: **Explore** (Case Studio), **Toolbox** (5 tools) and **Learn more** (About Evrithon, How to use it, Safety and Trust, Help and Support). The pages are in `views_new/info.py`. They are plain text, with no AI and no forms, and no team or contact details. Every page ends with a footer reminding that Evrithon is a learning tool, not a crisis service. First-time visitors see a one-time "New here?" card on the home screen.
