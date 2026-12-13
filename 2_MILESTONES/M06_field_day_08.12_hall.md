# Field day 8.12, hall with Nimer (ceiling ~5 m, shiny tile floor, people walking through)

Filled in during the day by Claude from the session logs (`3_EVIDENCE/m06_tracking/session_20261208_*`).

## Test 1 CHECK (13:06-13:12): all passed
- Pre-flight OK, drone battery 95 %, laptop 88 % on the charger.
- Camera tilt: PASS (3 pictures: level -> floor -> level; the automatic score was confused by people walking past, checked by eye).
- **Live cable pull (R7): PASS.** Freeze caught; 10.4 s after the beep, which includes walking to the cable (pure detection delay not measured live; offline 0.6 s on 7.12).

## Test 2 LEVEL STAND, run 1 (13:24, session_132406), manual keys, drone at ~2 m (climbed by hand)
- User recognised **99 %** of the minute, no wrong person (a man stood right next to her).
- **Not still:** turning busy 64 %, sliding busy 64 %; the user's box swung from far left to far right and back several times.
- Likely cause: turning AND sliding to correct the same error (double correction -> overshoot), maybe plus the user swaying.
- Next: repeat with turning only (`--no-slide`, now in FIELD_TODAY menu 2).
- Battery 80 -> 58 %. Landing by L: OK.

## Test 3 ABOVE STAND, run 1 (13:47, session_134704), auto
- Take-off and 8 s auto climb (estimate ~3 m), camera straight down (-90): **first top view in the hall.**
- **Not a valid stand test:** Nimer moved around and took the turban off (he wanted it to follow; menu 3 does not steer at all).
- User found 29 %, unsure 8 %, lost 62 % (mostly empty floor + strangers in the picture).
- **Finding: tracking held Nimer for ~15 s WITHOUT the turban** (85-100 s, same track ID 409; turban score 0.92 at the start of that stretch, then ~0; confirmed by Dareen that the man in the dark jacket is Nimer). Sticky ID worked as designed.
- Landing safety worked: the descent paused when someone was under the drone and went on once the spot was clear.
- The Land press failed ("Land confirmation screen did not appear"); it was landed by hand.
- Strangers walked under the drone: the area must be closed off for the next runs.
- Battery 100 -> 84 %. Speed 17.7 frames/s (laptop on the charger).

## Problems found today
1. DJI landing protection ("safe to land?") on the shiny floor -> code now taps OK up to 4 times.
2. After a battery change DJI Fly came back in **Follow** mode (START button) -> the take-off press did nothing. Check Manual Control before every take-off.
3. A shiny floor may make the drone drift when it only holds its own position (downward camera sees reflections). To check on the next stand-above run.
4. The walker needs one clear sentence per test (stand still vs follow) before take-off.

## Day ended 14:10 (Nimer left to eat). Open for TOMORROW 9.12
1. **ABOVE STAND, proper run** (menu 3): walker still under the drone, turban ON, 1 min, area closed. x3. Watch for drift over the shiny floor.
2. **ABOVE STEPS** (menu 4): single steps, the drone follows from above. First step the wrong way -> Esc. x2-3.
3. **LEVEL STAND, turning only** (menu 2, `--no-slide`): does the left-right swinging stop? Compare with run 1 (64 % busy).
4. Planned **turban-off** test (cue, 3 repeats, strangers nearby) - after 1-3.
5. **No side-camera video was taken on 8.12** (Gabi asked for it) -> tomorrow: side-phone recording before EVERY take-off (make it the first line of each test).
Before every take-off: DJI Fly in **Manual Control**; one clear sentence to the walker (stand still / follow).
