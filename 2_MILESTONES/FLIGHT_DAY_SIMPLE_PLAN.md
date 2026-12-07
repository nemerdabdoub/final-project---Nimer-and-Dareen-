# FLIGHT DAY - the simple run (7.12)

**Only two things to bring up on the laptop: double-click `FLIGHT_DAY.bat`, and print `4_DOCUMENTS/WALKING_CARD.pdf` for the user.**
The guide (`1_CODE/flight_day.py`) shows each step as a card (battery, PILOT / USER / HELPERS, what is filmed, pass line),
Enter = start, S = skip, Q = end. It asks 1-2 questions after each step and writes the field note
`2_MILESTONES/M06_field_day_<date>.md` by itself. Every run saves 2 videos (with boxes + CLEAN) and a CSV automatically.
No voice any more (Dareen 7.12): **2 beeps = new test, 1 beep = next move on the card, 3 fast beeps = warning** (stop, stand still);
the laptop shows the next move in big letters for the pilot. `--voice` brings the old voice back if ever wanted.

## The steps (fixed order, about 1 battery per flight)
| # | step | battery | time |
|---|---|---|---|
| 1 | pre-flight check | - | 1 min |
| 2 | ground checks, props OFF: camera tilt -16 and back; pull the phone cable 3 s | - | 3 min |
| 3 | **GABI'S LADDER (meeting 7.12), INDOORS, no wind:** STAND 60 s (drone must hover still) + STEP test (one step + stand still: 3 away, 3 right, 3 left; the drone FOLLOWS: forward/back + slides sideways, not only turning); a helper films from the SIDE with a phone; numbers printed by `m06_ladder.py` right after | 1 | 5 min |
| 4 | FROM ABOVE BY HAND, no flying: a helper holds the drone high (~2.5 m), laptop only watches (`--dry`), user walks around the room | - | 2 min |
| 5 | **GABI'S LADDER FROM ABOVE:** same STAND + STEP; the drone CLIMBS BY ITSELF, the pilot only watches H on the phone and presses SPACE at ~3 m (max 12 s); then the camera tilts to -30 deg with hands off; the drone keeps the distance it starts at (measured in the first 2 s); side camera again | 1 (change if < 60 %) | 6 min |
| 6 | RUN A = today's flight version, user follows the walking card | 2 | 6 min |
| 7 | RUN B = same walk + improvements (`1_CODE/flight_profile_B.txt`; + camera auto-tilt if step 2 passed) | 3 | 6 min |
| 8 | out of the picture: user walks out left / right, drone searches | 1 recharged (or a 4th) | 2 min |
| 9 | filming with SPACE: crossings in hover (2-3 helpers, 10 times), FROM ABOVE, DELAY x10, TURN SPEED | any charged | 10 min |
| 10 | results table of the day | - | 1 min |

## Rules for the day (built into the guide)
1. Only the steps on the list, in order. Skipping is allowed, adding is not.
2. No code changes on the day. Something breaks -> skip the step, note it (I), fix it at home.
3. New ideas -> press **I** in the guide: parked in the field note for after the day.
4. Each step has a time budget (shown on its card); over budget -> move on.
5. **MUST** = pre-flight check, ground checks, Gabi's ladder level, Gabi's ladder from above (with the side video). After these everything is a bonus.
6. A failed MUST step may be repeated once. Nothing else is repeated.

## Checklist - the night before
- [ ] 3 drone batteries charged (100 %), phone charged, laptop charged + charger in the bag
- [ ] Room booked/checked: ceiling >= 4 m (for the from-above ladder), floor with texture (not shiny/plain), good light, no fan/AC blowing
- [ ] Side camera: a helper with a phone (or a phone on a tripod/chair), filming the whole ladder, drone + user both in the picture
- [ ] Turban, printed `4_DOCUMENTS/WALKING_CARD.pdf`, phone cable
- [ ] On arrival: double-click `FLIGHT_DAY.bat` and follow the cards

## Before (Claude, when you say "flight day")
Twin tests of the new switches (~1.5 h on charger) -> winners written into `flight_profile_B.txt`; edge test (R5).
Bring: 3 charged batteries, laptop charger, phone cable, turban, printed walking card, 2-3 helpers (one in a red/similar shirt).

## After (say "flight day done")
Claude completes the field note: A vs B, ground checks, delay x10, live FPS on battery (R4), tracker re-runs on the clean videos (R1),
losses/recovery, crossing clips for CVAT (R3/R6). CPU-only FPS is measured at home (R4).
