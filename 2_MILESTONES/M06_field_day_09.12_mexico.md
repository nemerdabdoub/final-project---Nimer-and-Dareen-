# Field day 9.12: Mexico building (very high ceiling), Dareen solo, short permission
Filled in by Claude from the logs: `3_EVIDENCE/2026-12-09/` and `3_EVIDENCE/m06_tracking/session_20261209_102721*`.
Flying was allowed on the condition it stays short. **Stopped at ~10:29** because the noise disturbed a class.

## Test 1 CHECK (10:25)
- Camera tilt (G2): **PASS**.
- Pre-flight: 2 FAIL ("no readable picture from the phone", so the battery was unknown). The phone screen was probably not on DJI Fly yet; the battery was then read in flight as 91 %.
- Cable pull (G1) was not done today (done live on 8.12).

## Test 3 ABOVE STAND, run 1 (10:27, session_102721): the first PROPER stand-above
User (Dareen) stood still under the drone, holding the laptop, turban on.

**Sequence (from the event log):**
- Auto take-off.
- Climb 8.0 s at stick 0.5 (≈ 3 m by the 23 cm/s estimate; no wall stickers there), K pressed.
- Camera at −90° at 71 s; top-view turban search on.
- Stand 71–124 s: **52 of the planned 60 s** (stopped by Esc 7 s early).

**What the numbers say (623 frames, 71.4–123.9 s):**

| State | Share |
|---|---|
| FOLLOWING | 27.0 % |
| UNSURE | 27.8 % |
| LOST | 45.3 % |

- **The drone held its place well.** When the user was found, her box centre moved only ~50 px sideways and ~36 px up/down. The drone sent no steering (hover only). Two video frames 16 s apart show her in the same spot. → **No visible drift over this floor** (unlike the fear from 8.12).
- **Why "lost" so often:** the frames show a clear top view, with her and the turban plainly visible. But in LOST frames there is **no person box at all**. YOLO11m does not see a "person" from straight above (head + shoulders + laptop, no body shape). So the turban search has nothing to search in.
  - **This is a detector limit from above, not a turban-colour problem.** The 8.12 offline fix (whole box) only helps once a box exists.
  - Next (offline, on this video): search the turban colour in the whole picture when there is no person box from above, or lower the YOLO confidence for the top view. Measure on this clip before any flight.
- **Live speed on battery (R4):** 11.6 frames/s on average (YOLO11m, laptop on battery 86 %, the full session incl. video saving). Below our 15 FPS rule → on battery, YOLO11n or the charger. One run only.
- Drone battery 91 → 82 %.
- How it landed after Esc: to be added by Dareen.

## Not done today (moved)
- Test 3 run 2, test 2 (turning only), test 4 (ABOVE STEPS).
- Side video: was the side phone recording? To be added by Dareen.
- A place without classes is needed: ask Dan Feldman's drone lab (flights behind a net, as Arkadi wrote on 8.10) for a fixed slot.
