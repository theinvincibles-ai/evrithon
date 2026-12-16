# Known limitations (honest list)

- **Live Gemini works with a real key** (confirmed 2026-12-05 with gemini-3.5-flash-lite), but Gemini is sometimes overloaded. The app retries, tries the next model, and after about 20 seconds switches to labelled offline mode so a demo never hangs.
- **Gemini model names change.** Defaults are tried in order with automatic fallback; set `GEMINI_MODEL` if all fail. The list was taken from Google's model page (updated 2026-10-28) and was not verified against your key.
- **Offline mode is much simpler than AI.** On 50 new chats it was never tuned on (data/heldout_dataset.json) it gets 46/50, but those chats were written by the same team, so real students' chats will be harder. It only matches word patterns, so it misses sarcasm, slang and anything not in its word lists. It knows only a handful of common Hinglish words; with live AI, Hinglish is read much better. It is always labelled.
- **Offline Integrity Mirror cannot run the AI experiment** - it only compares the two stories by shared words.
- **Rumour tracker uses word lists in English.** It spots patterns; it cannot tell whether a claim is true.
- **Ripple Simulator is a teaching model.** The network, numbers and risk score are simple invented rules, not a prediction about real people. A person counts as having seen a changed version if a friend who forwarded it edited it or passed on a changed copy, so the main choices compare fairly: Forward is never lower than Don't forward, and Verify is never higher than Don't forward (tested over 1,400 settings). Interventions that are not the main choice are still compared on average.
- **Safety filters are word-based and imperfect.** The danger check was widened on 16 Dec (for example "kms", "unalive", "end it all", "mar jana hai"), but new slang will always appear. The filter can miss unsafe wording and can wrongly remove harmless sentences. No accuracy percentage is claimed; none was measured.
- **Privacy hiding is pattern-based.** It catches phone numbers, emails, links, social handles, passwords, simple addresses and ID numbers. Senders' names are swapped for Person A, B... before a chat goes to Gemini, but a name that is only mentioned (never a sender) is not hidden. The app tells users to use made-up names.
- **Languages:** English, plus Hindi written in English letters (Hinglish) when live AI is on. Pictures: a screenshot of a chat can be read into text with live AI (you check and edit the text before it is analysed). Offline mode cannot read pictures. No accounts, no database, nothing saved.
- **Screenshot reading and Hinglish with live AI are untested with a real key.** Offline word rules for Hinglish are tiny and unmeasured.
- **Accuracy numbers:** docs/ACCURACY_REPORT_OFFLINE.md uses the 20 chats the rules were tuned on (NOT a fair test). docs/ACCURACY_REPORT_HELDOUT_OFFLINE.md uses 50 new chats (fairer, but written by the same team). Run `python scripts/evaluate_accuracy.py --heldout` with a key, or the sidebar button, for the live number.
- **AI answers can be wrong or vary between runs.** The UI says so.
- **Not a crisis service.** It shows help information but cannot contact anyone.
- **Gemini data handling:** in live mode the (privacy-filtered) text goes to Google. Check Google's terms for your key's plan (free-tier data may be used to improve Google products).
- **Case Studio hand-offs are simple rules.** The rumour retellings are found by shared words, so a rumour that is rephrased a lot may not be matched (you can edit or add versions by hand). "Side B" of the AI Mirror is a story that you write or that comes with the demo case; the app does not invent the other person's side. The "better plan" in the report is one fixed plan (verify, report, tell an adult, support), not advice tailored to a real situation.

## New UI (iPhone) limits
- Phone times are illustrative (unless the chat line has a real time). The phone frame is only a picture.
- Chips come from the analysis and from fixed word rules, so some unkind messages get no chip.
- Pretend classmates are made up and always labelled; they are not a prediction of real behaviour.
- Typing in the phone uses Streamlit's message box under the phone, because the phone itself is a picture.
- Not yet tested: live Gemini replies for the coach and classmates, a screen-reader pass, an automated contrast audit.
