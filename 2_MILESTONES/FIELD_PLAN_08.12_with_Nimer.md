# Field plan 8.12, with Nimer, about 12:50 to 15:00-15:30. ONE file: `FIELD_TODAY.bat`

Goal (Gabi 7.12): stable hover + single steps, level AND from above, with **side-camera video**.
No new features today. Whatever is not done goes to the next field day (before 12.12).

## Bring (check before you leave, 2 min)
- Laptop + its charger. Drone + **all batteries + battery charger** + a plug or power bank, so you can charge between tests.
- S10 + cable (drone phone). A second phone = side camera. Turban. Tape measure if you have one.
- A red or purple top for Nimer if he has one (wrong-person test happens by itself, see below).

## Where
- **Hall or big room, indoors, no wind.** For tests 3-4 the **ceiling must be 4 m or more**. Ask or measure first.
  If it's lower: skip 3-4, and do 2 and 5 twice instead.

## Roles
- **Nimer = pilot + laptop.** Phone (DJI Fly, Manual Control) in his hand the whole time, laptop next to him.
  He presses SPACE / D / K at the height question and Esc if anything looks wrong.
- **Dareen = walker** (turban on). Follow the laptop voice.
- **Side camera** = a phone on a chair or table, 3-4 m to the side, whole drone + you in view.
  Start recording BEFORE each take-off and say the clock time aloud (that links the video to the session file).

## Timeline (one test = about 20-35 % battery; start each test at 60 % or more, put empties on the charger at once)

| Clock | `FIELD_TODAY.bat` | Repeats | What you do | Pass when |
|---|---|---|---|---|
| 12:50-13:05 | **1 CHECK** (no flying) | 1 | drone on the ground; window asks to watch the camera tilt, then **pull the phone cable for 3 s** (R7) | all OK; "VIDEO FROZEN" within ~1 s |
| 13:05-13:35 | **2 LEVEL LADDER** | **2** | stand 4 m in front of the drone; voice: stand 1 min, then steps 3 away / 3 right / 3 left | drone stays still while you stand; every step followed the right way, then stops |
| 13:35-14:15 | **3 ABOVE: STAND** | **3** | stand 1.5 m NEXT to the drone; it climbs ~6 s (~2.6 m). Nimer: SPACE until it is about **1.2 m above your head (~2.9 m)**, then K; camera goes down -> **step under it**, stand still 1 min | you are the green box >= 80 % while under it; lands by itself after you step out |
| 14:15-14:45 | **4 ABOVE: STEPS** | **2-3** | same start; under the drone, voice: steps away / right / left | drone moves over you after each step, **never the wrong way** |
| 14:45-15:05 | **5 OUT OF PICTURE** (R2) | **2** | level flight; walk out of the picture left, come back; then right | note the seconds until it finds you again |
| 15:05-15:15 | **6 RESULTS** (no flying) | 1 | read the numbers, send them to Claude | - |

**If test 4 goes the wrong way on the first step:** Esc at once, land, tell Claude (it's a one-line sign fix).
**If time runs short:** cut 5 first, then the third repeat of 3. Never cut 2: it's Gabi's first ask.

## Free extra results (no extra time needed)
- **Wrong person (from above):** Nimer stands as pilot near you, so he is often in the drone's picture.
  The green box must **never** be on him. If he wears red, this tests the red-shirt risk too.
- **R4 live FPS:** unplug the laptop charger for one run of test 2 and say "on battery" in chat. The FPS saves by itself.

## After each test, send Claude 3 things
1. Which number in the menu, and repeat 1 / 2 / 3.
2. Anything odd (it went the wrong way, wobbled, a person was picked wrong, landed by hand).
3. For 3-4: Nimer's eye guess of the height when he pressed K.

Everything else (videos raw + annotated, battery, FOLLOWING %, sticks, FPS) saves by itself in `3_EVIDENCE/m06_tracking/`.

## Safety (always)
- Phone in Nimer's hand. Esc = hover, `FORCE_LAND.bat` = land now. Battery >= 40 % hard limit.
- Nobody else within 3 m. Never stand under the drone below 4 m of ceiling.
