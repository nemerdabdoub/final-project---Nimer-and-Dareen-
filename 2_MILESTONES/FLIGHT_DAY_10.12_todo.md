# Flight day 10.12 – to-do (simple, in order)

Every flight: phone in the pilot's hand (DJI Fly, **Manual Control**), battery **≥ 60 %** at take-off, the **side camera filming**,
Esc = hover, `FORCE_LAND.bat` = land now. Run everything from `FIELD_TODAY.bat`. **Nimer gives the OK before every step.**
After each flight: menu 6, then Claude gives the numbers in **one line** (measured / estimated / not done).
The code also saves the full phone screen every ~10 s by itself (N9), so nothing to do for that.

**Order for today:** tests that need 2–3 people FIRST, one-person tests after.
Tests 5 and 6 need a **third person**: ask someone nearby.
**Battery:** ~8.5 %/min in the air, one flight 3–4 min → plan **1–2 flights per battery** (9.12 logs: 7–24 % per flight, so
sometimes 3) → recharge between flights.

## Before leaving home
- [ ] All drone batteries charged + battery charger + laptop charger + phone charger
- [ ] Tape + a marker: marks on a wall at 1.5 / 2.0 / 2.5 / 3.0 m (height ruler for the side video)
- [ ] Phone/tripod for the side video; a red top for the crossing person (if anyone has one)

## PART 1 – needs 2–3 people (first)
| # | Menu | People | What to do | We should see | Time |
|---|---|---|---|---|---|
| 1 | **1 CHECK** | nobody under the drone | press 1, wait | PASS lines | 3 min |
| 2 | **4** ABOVE: STEPS (high room, ~2.5–3 m) – **check A** | 2: Nimer + Dareen under the drone | when the voice says "Step test from above" (camera already down), Dareen stands right next to Nimer for 5 s (phone in hand), then steps out | voice "Only the user under me" + "LOCK UNDER WAIT", then it locks **Nimer** (not Dareen) | 5 min |
| 3 | **8** LOW CEILING ABOVE: STEPS | Nimer = user under the drone, Dareen = pilot | stand still, then steps when the voice says | "LOCK UNDER" + "KEEP LOCK" in the log; following ↑ vs 9.12 (Nimer 0–41 %) | 5 min |
| 4 | **10** STEPS FASTER | Nimer = user, as 3 | same steps | more following than 3, no swinging (side video) | 5 min |
| 5 | **9** PROFILE B + **crossing ×3** | 3: user, second person crossing **in front of** the user (once in red if possible), pilot | user stands; the second person crosses 3× | **0 wrong person** (A3); crossing clips for HOTA/IDF1 (R3) | 5 min |
| 6 | **2** LEVEL LADDER + **walk-in to ~1 m** | 3: user, second person, pilot | at ~30 s the second person walks to ~1 m of the drone and back | **one** close alarm (+ saved picture) at ~1 m, **none** otherwise (N1) | 5 min |

If a test fails badly (e.g. 3 never finds Nimer), do not repeat it 3×: note it, go to the next one, we fix it after the flights.

### New fixes (10.12 morning) – checked ON THE WAY, no extra flights
Code fixed and tested on the computer (21/21 direction checks, simulator runs to landing), **not flown yet**. Watch for these during the tests above:
| Fix | In test | Watch (pilot / side video) | PASS = | If it goes wrong |
|---|---|---|---|---|
| F1 turban steering really moves the drone (from above, YOLO lost him but the turban is seen) | 2, 3, 4, 8 | when the screen shows UNSURE/LOST from above, does the drone **slide slowly toward the user**? | slides toward him (log `steer = turban` + side video shows it moving) | slides AWAY / toward something red → **Esc**, tell Claude, fly the rest without it |
| F2 voice "Come back under me" never silent | 2, 3, 4, 8 | when the drone cannot see the user from above for > 2 s | the voice comes (every 6 s) – no 10 s of silent hovering | silence > 5 s while lost → note the time |
| F3 lock under | 3, 4 | first 10 s of the test, user right under the drone | log "LOCK UNDER" + following starts fast | locks nobody → note it |
| F4 check A (2 people under) | 2 | Dareen next to Nimer for 5 s | voice "Only the user under me" + then locks **Nimer** | locks Dareen → note it (0 wrong person is the rule) |
| F5 keep the user between tests | any 2-test run (2, 6) | second test starts | log "KEEP LOCK" + no LOST at the start | LOST at the start → note it |
| F6 new numbers in menu 6 | every flight | menu 6 after landing | following %, losses, recovery s, longest s, id changes per test | missing → tell Claude |

To make F1 happen for sure in test 3: after the steps, Nimer takes **one big step out** so only his head/turban is at the picture edge, and stands still 5 s.

## PART 2 – one person (after)
Dareen = user **and** pilot (phone in hand, as on 9.12).
| # | Menu | What to do | We should see | Time |
|---|---|---|---|---|
| 7 | **N11 by hand** (no script) | take off by hand, hover ~2 m, tap the full-screen icon `[ ]` in DJI Fly → **phone screenshot**; tilt the camera fully down → **screenshot of the angle**; **exit full screen**, land | is there an "H" number on the full screen? the angle = −90? | 3 min |
| 8 | **4** ABOVE: STEPS (high room) at **2 m**, then **2.5 m**, then **3 m** (one flight each) | SPACE to climb to the tape mark, K, steps | which height follows best (N5) | 3 × 5 min |
| 9 | **9** PROFILE B, **60 s walk** (8b – work-plan requirement for tracking!) | walk slowly back and forth / in a circle for 60 s, level | following ≥ 90 %, number of losses counted | 5 min |
| 10 | **11** DELAY ×10 | nobody needed, still scene; press 11 only | 10 delay values (N8) | 5 min |

**If time/battery is left:** menu 5 OUT OF PICTURE (walk out left 5 s, back; then right; ×2 → re-find time, R2);
menu 7 ABOVE: STAND (one more, for n = 3).
**With one person only:** test 1, then part 2 (7 → 10). A helper for 10 minutes = tests 5 + 6.

## Field-day additions (R1–R4) – where each one is covered
- R1 real-flight tracker test on clean drone footage → every flight records `_raw.mp4` (nothing extra)
- R2 out-of-frame test → menu 5 (if time)
- R3 crossing clips for HOTA/IDF1 → test 5
- R4 live YOLO11m FPS on battery → logged in every flight (laptop OFF the charger for at least one flight)

## At the end
- [ ] Menu 6 RESULTS, copy the phone screenshots (N11) into `3_EVIDENCE/2026-12-10/`
- [ ] Tell Claude "we finished the flights": Claude checks logs + videos and runs the after-flights list
