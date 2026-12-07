**Flight day (7.12): double-click `FLIGHT_DAY.bat` -> `1_CODE/flight_day.py` guides every step (runs `session.py`, `ground_checks.py`, `m06_follow.py`, `m06_control_quality.py`); user holds `4_DOCUMENTS/WALKING_CARD.pdf` (beeps, no voice). Plan: `2_MILESTONES/FLIGHT_DAY_SIMPLE_PLAN.md`. `AUTO_TESTS*.bat` = old way, not needed.**

# Code map — the whole flight code on one page (Dareen, 7.12)

There are ~45 files in `1_CODE`, but **a flight uses only 7 of them**. The rest are experiments from the detection milestone
(`m05_*.py`), test tools, and the lab's files. Learn these 7 and you can explain the project.

## What happens when you double-click `AUTO_TESTS.bat`

```
AUTO_TESTS.bat
  └─ run_with_adb.py        (finds adb, starts the real script)
      └─ session.py         (the test day: take off → TURN / FOLLOW / SIDE / ORBIT → land, speaks to the user)
            │  every frame (~19 per second):
            ▼
   1. drone_interface.py    get_frame()           → the picture from the drone (through the phone)
   2. YOLO11m (ultralytics) "boxes around people"
   3. BoT-SORT (ultralytics) "a NUMBER per person, the same from frame to frame" (Kalman inside)
   4. m05.py + user_score.py "how much does each person look like the user?" (turban colour on the head + clothes colours)
   5. m06_follow.py  Follower   "which number is the user?"  → FOLLOWING / UNSURE / LOST
   6. m06_follow.py  Controller "how to move" → yaw (turn) + forward stick values
   7. drone_interface.py    send_speeds() / stop() → presses the virtual joysticks in DJI Fly
```

## The 7 files in one line each (+ the question an examiner will ask)

| file | what it does | examiner asks → short answer |
|---|---|---|
| `drone_interface.py` | the ONLY file that talks to the drone (take off, land, joysticks, battery, picture) through the phone app | "Why one file?" → change the drone = change one file. No SDK on the Neo, so we mirror the phone (scrcpy + ADB). |
| `session.py` | the flight test day: steps, voice commands, safety (battery 30 %, people too close, Esc, FORCE_LAND) | "What if it goes wrong?" → every state has a safe action: hover; FORCE_LAND works any time. |
| YOLO11m | finds people in the picture | "Why 11m?" → most accurate in our tests (paired test p = 0.016), 18–21 FPS on battery. |
| BoT-SORT | keeps a number per person; Kalman predicts where each box will be; corrects for the drone turning | "Why BoT-SORT?" → 6 trackers tested, tied; it is the only one that corrects camera motion. |
| `m05.py`, `user_score.py` | turban colour on the top 20 % of each box (+ contrast with the background), clothes colour learned at take-off | "How do you know it is the user?" → a marker (turban) + clothes, scored 0..1 per person. |
| `m06_follow.py` | **Follower**: sticky user number, guarded switch (another person must look like the user for 1 s and clearly better), re-lock by position (7.12). **Controller**: turn ∝ how far the user is from the centre, forward ∝ size error, limits and dead zones | "Why does it lose the user?" → see `M06_follow_fix_relock_07.12.md`. |
| `twin.py` | **digital twin**: replays a real video, moves a virtual camera window like the drone would, runs the SAME Follower + Controller → test changes without flying | "How did you test without flying?" → twin, validated 50 vs 55 % against a real flight. |

## Words you need
- **detector** = finds people (YOLO). **tracker** = gives each person a number over time (BoT-SORT).
- **Kalman filter** = predicts the next position of each box from its motion (inside the tracker).
- **ID / track number** = the tracker's number for a person. It can change (occlusion, fast turn) → our re-lock rules.
- **FOLLOWING** = user known → move. **UNSURE** = just lost (< 2 s) → slow search turn. **LOST** → hover.
- **hold-out** = a clip we never tuned on (session 2) → honest test.
- **twin** = replay of a real video with a virtual drone camera.

## Not needed for the flight (you can ignore)
`m05_*.py` (detection experiments, results already in the notes), `m06_track.py` (older tracking comparison),
`m07_orbit_sim.py`, `label_tool.py`, `make_video_gallery.py`, `latency_test.py`, `FPVdemo.py`, `scrcpy_demo.py`;
lab files `DJIneo.py`, `scrcpy.py` (not ours, not in git).
