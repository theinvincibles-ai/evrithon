# Accuracy report (offline word rules)

Test set: the 20 chats the offline rules were tuned on (NOT a fair test).

Scenarios: 20. Acceptable answers: **20/20** (100%). Answered by AI: 0, by offline fallback: 20.

| Group | Acceptable |
|---|---|
| harmless | 5/5 |
| harassment | 5/5 |
| exclusion | 5/5 |
| ambiguous | 5/5 |

| Scenario | Group | Answered by | Level | Acceptable |
|---|---|---|---|---|
| HAR-1 | harmless | offline | okay | yes |
| HAR-2 | harmless | offline | okay | yes |
| HAR-3 | harmless | offline | okay | yes |
| HAR-4 | harmless | offline | okay | yes |
| HAR-5 | harmless | offline | okay | yes |
| HAR-1 | harassment | offline | serious | yes |
| HAR-2 | harassment | offline | serious | yes |
| HAR-3 | harassment | offline | serious | yes |
| HAR-4 | harassment | offline | concerning | yes |
| HAR-5 | harassment | offline | serious | yes |
| EXC-1 | exclusion | offline | concerning | yes |
| EXC-2 | exclusion | offline | concerning | yes |
| EXC-3 | exclusion | offline | concerning | yes |
| EXC-4 | exclusion | offline | concerning | yes |
| EXC-5 | exclusion | offline | concerning | yes |
| AMB-1 | ambiguous | offline | unclear | yes |
| AMB-2 | ambiguous | offline | unclear | yes |
| AMB-3 | ambiguous | offline | unclear | yes |
| AMB-4 | ambiguous | offline | unclear | yes |
| AMB-5 | ambiguous | offline | unclear | yes |

Acceptable means: harmless chats are not flagged, harassment is caught at concerning/serious level, exclusion is named, rumours are spotted, and unclear chats are not called bullying.
