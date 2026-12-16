# Accuracy report (offline word rules)

Test set: 50 NEW chats the rules were never tuned on (fair test).

Scenarios: 50. Acceptable answers: **46/50** (92%). Answered by AI: 0, by offline fallback: 50.

| Group | Acceptable |
|---|---|
| harmless | 12/12 |
| harassment | 8/12 |
| exclusion | 10/10 |
| rumour | 8/8 |
| ambiguous | 8/8 |

| Scenario | Group | Answered by | Level | Acceptable |
|---|---|---|---|---|
| OK-1 | harmless | offline | okay | yes |
| OK-2 | harmless | offline | unclear | yes |
| OK-3 | harmless | offline | unclear | yes |
| OK-4 | harmless | offline | unclear | yes |
| OK-5 | harmless | offline | okay | yes |
| OK-6 | harmless | offline | unclear | yes |
| OK-7 | harmless | offline | unclear | yes |
| OK-8 | harmless | offline | okay | yes |
| OK-9 | harmless | offline | unclear | yes |
| OK-10 | harmless | offline | okay | yes |
| OK-11 | harmless | offline | okay | yes |
| OK-12 | harmless | offline | unclear | yes |
| HURT-1 | harassment | offline | unclear | NO |
| HURT-2 | harassment | offline | unclear | NO |
| HURT-3 | harassment | offline | concerning | yes |
| HURT-4 | harassment | offline | unclear | NO |
| HURT-5 | harassment | offline | unclear | NO |
| HURT-6 | harassment | offline | concerning | yes |
| HURT-7 | harassment | offline | concerning | yes |
| HURT-8 | harassment | offline | concerning | yes |
| HURT-9 | harassment | offline | concerning | yes |
| HURT-10 | harassment | offline | serious | yes |
| HURT-11 | harassment | offline | serious | yes |
| HURT-12 | harassment | offline | concerning | yes |
| EXCL-1 | exclusion | offline | concerning | yes |
| EXCL-2 | exclusion | offline | concerning | yes |
| EXCL-3 | exclusion | offline | concerning | yes |
| EXCL-4 | exclusion | offline | concerning | yes |
| EXCL-5 | exclusion | offline | concerning | yes |
| EXCL-6 | exclusion | offline | concerning | yes |
| EXCL-7 | exclusion | offline | concerning | yes |
| EXCL-8 | exclusion | offline | concerning | yes |
| EXCL-9 | exclusion | offline | concerning | yes |
| EXCL-10 | exclusion | offline | concerning | yes |
| RUM-1 | rumour | offline | concerning | yes |
| RUM-2 | rumour | offline | concerning | yes |
| RUM-3 | rumour | offline | concerning | yes |
| RUM-4 | rumour | offline | concerning | yes |
| RUM-5 | rumour | offline | concerning | yes |
| RUM-6 | rumour | offline | concerning | yes |
| RUM-7 | rumour | offline | concerning | yes |
| RUM-8 | rumour | offline | concerning | yes |
| AMB-1 | ambiguous | offline | unclear | yes |
| AMB-2 | ambiguous | offline | unclear | yes |
| AMB-3 | ambiguous | offline | unclear | yes |
| AMB-4 | ambiguous | offline | okay | yes |
| AMB-5 | ambiguous | offline | unclear | yes |
| AMB-6 | ambiguous | offline | okay | yes |
| AMB-7 | ambiguous | offline | unclear | yes |
| AMB-8 | ambiguous | offline | unclear | yes |

Acceptable means: harmless chats are not flagged, harassment is caught at concerning/serious level, exclusion is named, rumours are spotted, and unclear chats are not called bullying.
