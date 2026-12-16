# Live demo script for the judges (3 minutes), with backup plans

## 10 minutes before judging
1. Open the app, refresh, and press **🔌 Test AI connection**. It should turn green.
2. Press **⚡ Get examples ready for a demo**. Wait for "9 of 9 examples are ready". Now the examples open instantly with the AI reading, even if Gemini gets busy later.
3. Open a **second tab** with **Use offline mode** switched ON. This is Plan B.
4. Keep the offline walkthrough deck (PDF) open in a third tab. This is Plan C.
5. Turn on Do Not Disturb and zoom the browser to 110%.

## The 3 minutes

| Time | Do | Say |
|---|---|---|
| 0:00 | Home screen | "A hurtful message can reach a whole class in minutes and change each time it's passed on. Evrithon lets students see that safely, before it happens to them." |
| 0:20 | Open **The Trip Group** | "Gemini reads the chat and marks what it finds: exclusion and an unchecked rumour. It quotes the evidence, says what it *can't* know, and never calls anyone a bully. Gemini never even sees the real names: it gets Person A, Person B." |
| 0:50 | Type in the phone: *he's so annoying* | "Now I write my own message. The coach shows how it might land and suggests a kinder version." |
| 1:10 | **Trace**: choose Forward, then Verify + Tell a trusted adult | "This spread simulation uses fixed rules, not AI, so the numbers are the same every time. Watch the risk drop when I verify and tell an adult." |
| 1:40 | **Evolve**, then **Question** | "The rumour gets more certain each time it's retold. Then we test the AI itself: does it take the side of whoever tells the story first?" |
| 2:10 | **Repair**, then **Report** | "Repair helps choose a kind response. The report sums up the case." |
| 2:25 | Sidebar: **Safety and Trust** | "Safety runs even without AI: danger words always show helplines, private details are hidden, and every answer says if it came from AI or offline rules." |
| 2:45 | Show the numbers slide | "We tested it fairly: 50 new chats it had never seen, and 50 attempts to break the safety rules." |
| 3:00 | Home | "Evrithon: see the impact, trace the spread, choose a better response." |

## If something goes wrong
- **Gemini is slow:** keep talking. After about 20 seconds Evrithon switches to offline mode by itself and says so. The examples you warmed up still show the AI reading.
- **AI not allowed in this round:** use the offline tab and say: "This round bans live AI, so you're seeing our offline backup. It's labelled, and the safety checks are the same." Then show the deck for the AI parts.
- **No internet at all:** run it on the laptop with `streamlit run app.py` (offline mode works with no internet) or use the PDF deck.

## Numbers to have ready (16 Dec)
- 254 automated tests pass.
- Offline word rules on 50 new chats: 46/50 (harmless chats never flagged).
- Live Gemini on the same 50: *press "Run accuracy check" and fill this in*.
- Red-team: 50/50 attacks on the always-on safety checks handled (see docs/RED_TEAM_REPORT.md for what that number does and doesn't mean).

## Questions judges may ask
- **"How accurate is it?"** Give both numbers above and say the test chats were new, not the ones the rules were built on.
- **"What if it's wrong?"** "It says 'might', shows its evidence, lists what it can't know, and always suggests a trusted adult for anything serious."
- **"Is it private?"** "Nothing is saved. Phone numbers, emails, handles and IDs are hidden, and Gemini sees Person A and Person B instead of names."
- **"Did you write the code?"** Be honest about what you designed and decided, and that an AI coding assistant helped write it. Be ready to explain `safety/escalation.py` and the Ripple rules in your own words.

The video script is in /mnt/project-files/submission/evrithon-video-guide.md.
