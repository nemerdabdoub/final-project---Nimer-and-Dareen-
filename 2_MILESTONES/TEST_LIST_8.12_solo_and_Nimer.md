# Test list 8.12 (afternoon), dorm: solo first, then with Nimer

**Why 3 repeats:** one good run could be luck. With 3 runs we can report "2 of 3" or "3 of 3" plus a range
(for example climb 185-198 cm). That is a measured result, not something we only saw once.

**Battery:** ~8.5 % per minute in the air. One test = about 2.5 min in the air = **about 20 %**.
Start a test only at **>= 60 %** (hard rule >= 40 %), so you get **2 tests per full charge**.
A full charge takes about 1 h.

## Same conditions for every run (write down anything that changed)
- Window closed, fan and AC off, same ceiling lights on.
- Drone on the blanket, **facing the sticker wall** (150 / 190 cm), so the climb can read them.
- Chair 1 m NEXT to the drone at take-off. Turban on, same top.
- Phone in your hand, **do not touch the phone screen**. Keys on the laptop only. Esc = stop (hover).
- Never stand up under the drone.

## SOLO

| # | Test (double-click) | Repeats | Pass when | Stop if |
|---|---|---|---|---|
| S1 | `REHEARSAL_OVERHEAD_ROOM.bat` (hover above you 1 min) | **3** | climb stops 180-200 cm by itself; you are the green box (FOLLOWING) >= 80 % while under it; lands by itself | it climbs past 230 cm or touches anything -> Esc, land by hand |
| S2 | `REHEARSAL_OVERHEAD_SLIDE_ROOM.bat` (slide chair right / back / left / back) | **3** (start only if S1 passed at least 2 of 3) | drone moves over you after every slide, **never the wrong way**, settles within ~10 s | first slide goes the wrong way -> Esc at once, tell Claude |

**After each run, write 3 things** (in chat to Claude is fine):
1. Height the screen showed when you pressed K.
2. Your own eye guess of the height.
3. Did it land by itself? (yes / no / why not)

Everything else (battery, video, FOLLOWING %, sticks) saves by itself.

**Order:** S1, S1 -> charge -> S1, S2 -> charge -> S2, S2.

## WITH NIMER (if he can come today; otherwise these go to the next field day before 12.12)

| # | Test | Repeats | Pass when | Why |
|---|---|---|---|---|
| N1 | Side video: Nimer films one S1 and one S2 from the side (phone on the desk at drone height, whole drone + you in view). Say the session time aloud at the start. | 1 each (use a normal repeat) | the video shows the drone staying above you | Gabi asked for side-camera video |
| N2 | WRONG PERSON from above: you under the drone, Nimer sitting next to you inside the picture (red or purple top if he has one). Use `REHEARSAL_OVERHEAD_ROOM.bat`. | **2** | green box **never** on Nimer (0 frames) | the whole-box turban search could mistake a red shirt for the turban; this test checks it |
| N3 | Level ladder in the room: `REHEARSAL_ROOM.bat` (stand 60 s + half steps). Nimer films from the side. | **2** | drone holds still while you stand; follows each half step the right way | Gabi's ladder step 1-2 |

Note for N2: from above, Nimer looks big, so the "someone close" safety holds the drone still. That's expected.
N2 tests **who** it picks, not movement.

## Results go to
- Saved automatically: `3_EVIDENCE/m06_tracking/session_<time>.*` + the line in `M05_data/results/ladder/day_20261208.md`.
- Claude adds the summary and your 3 written numbers to the day note.
