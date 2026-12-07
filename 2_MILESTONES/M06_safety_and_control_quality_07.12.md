# Tracking (7.12): frozen-picture stop + how well the drone keeps the user centred (Dareen)

Two standard follow-me checks that the earlier teams did not have. Both measured offline; neither flown yet.

## 1. Frozen-picture stop (safety) - CODED, tested offline, ON by default
**Problem found in the lab library code (checked, not assumed):** `scrcpy.getLastFrame()` returns the LAST frame again when the
video stream stalls, and `DJIneo.move()` keeps the virtual stick HELD (touch down) until the next move. So with a frozen stream
our loop would keep steering on an old picture and the drone would keep turning.
**Fix:** `FrozenWatch` in `1_CODE/m06_follow.py`: if the centre of the picture (DJI Fly overlays at the edges ignored) has not
changed for 0.6 s, or no frame came for 0.6 s -> state VIDEO_FROZEN, sticks released (hover), voice "Video frozen. Hovering."
In `m06_follow.py` and `session.py` (AUTO_TESTS). Switch off: `--no-freeze-stop`.

**Offline test (17 recorded clips, 22 min, loop simulated at 20 Hz):**
| test | result |
|---|---|
| injected 3 s freeze in the middle of every clip | detected every time after **0.58-0.68 s** (17/17) |
| normal camera footage | **0 false stops** |
| natural stops it found by itself | 2, both correct: session 2 (22.11) 138-227 s = **DJI Fly "Signal lost. Disconnected from aircraft"** (grey frozen picture, then black) and a connection-test clip 15-22 s = DJI Fly menu, no camera |
So the danger is real in our own footage: a 89 s signal loss on 22.11 during which YOLO could still see people in the frozen grey picture.
**Limits:** a false stop only means hover (safe side). Not tested live: on the next field day, drone ON THE GROUND, props off,
pull the phone cable for 3 s -> the laptop must show VIDEO FROZEN and release the sticks (field-day list R7).

## 2. How well it keeps the user centred (controller quality) - MEASURED from the 25.11 flight logs
Script `1_CODE/m06_control_quality.py`, table `M05_data/results/control_quality_07.12/flight_table.md`. Only while FOLLOWING.
| run (25.11, YOLO11n, max yaw 0.2) | following s | centred % (inside dead band) | mean off-centre (0 = middle, 1 = edge) | near edge % | yaw at max % | direction changes / min |
|---|---|---|---|---|---|---|
| yaw only, run 1 | 19.9 | 27 % | 0.27 | 7.9 % | 12.6 % | 6.0 |
| yaw only, run 3 | 23.4 | 29 % | 0.22 | 0 % | 2.7 % | 2.6 |
| distance + yaw (16:34) | 9.6 | 26 % | 0.27 | 0 % | 21 % | 6.3 |
| auto run TURN test | 14.4 | **12 %** | **0.44** | **19.7 %** | **47 %** | 0 |
| auto run FOLLOW test | 34.2 | 33 % | 0.26 | 7.6 % | 11.8 % | 5.3 |
| auto run SIDE test | 13.8 | 14 % | 0.42 | 8 % | 5.6 % | 13.0 |
**Reading.**
- Normal following: the user is on average a quarter of the way from the centre to the edge and inside the dead band ~30 % of
  the time - expected for a P controller with a dead band of 0.15 and ~0.5 s delay.
- **TURN test (user walks an arc): the turn speed is the limit** - the stick was at the maximum 47 % of the time, the user stayed
  far off-centre (0.44) and near the edge 20 % of the time. -> supports testing a higher max yaw / edge boost (R5) on fast walks.
- Real direction changes 2.6-6 per min (SIDE 13). The twin showed 11 per min after the 7.12 fix -> watch for wobble in flight.
- These numbers are the baseline for the next flight (same script on the new logs).
**Limits:** 7 runs, 2.5-34 s of following each; flown with YOLO11n and max yaw 0.2 (the next flights use 11m and 0.25).

## 3. Three improvements CODED 7.12 (all OFF by default; twin test after the meeting, on charger)
Each is a switch in `m06_follow.py`, `session.py` (AUTO_TESTS) and `twin.py`; nothing changes in a flight until the twin shows a gain.
| what | why (where it comes from) | switch | twin test |
|---|---|---|---|
| **PD controller** (D = reacts to how FAST she moves off-centre) | part of our design; Team C used PD; damps the overshoot caused by the 0.5 s delay | `--kd 0.1` | `--sweep-control`: P / smoothing 0.5 / PD 0.1 / PD 0.2 / prediction / PD + prediction |
| **Smoothed position** | removes box jitter (standard before a controller) | `--smooth 0.5` | same sweep |
| **Search when lost**: slow turn ON THE SPOT toward the side she left, max one full turn (~27 s), then hover + "Lost you. Hovering." | the plan line "losses + recovery"; Team A/B only waited; commercial follow-me drones search | `--search-lost` | `--sweep-search`: hover vs search |
| **Appearance gallery**: up to 20 clothes views, learned ONLY while the turban confirms her and nobody overlaps her box; score = mean of the best 3 | Team A kept ~20 images of the user; industry trackers update appearance online only when identity is certain - stricter than Team A (they saved views without a confirmation rule) | `--gallery` | `--sweep-gallery` on session 1 + hold-out (labels: wrong-person frames must stay 0) + indoor auto run |
Also fixed: the twin now gives the controller its VIDEO time (before, the delay prediction used the computer clock, wrong when the twin runs slower than real time) -> earlier twin results with `--predict` are not comparable.
Smoke test (25 s of session 1, all switches on): runs, gallery learned 10 views. Real results: not yet.

**Safety of the search (industry practice, what we do):** only yaw on the spot (no climb, no forward/side: the Neo has no obstacle
sensors), time limit one turn, stops at once when found / low battery / frozen video / Esc / FORCE_LAND, voice tells the user,
only after she was followed once (not before the first lock), pilot holds the phone in Manual Control. Not done: climbing to see
more (indoor ceiling, people) and flying above head height - **ask Gabi**; flying at ~2.5 m with the camera tilted down
(`gimbal.py`) is the "from above" test that is already planned, and it also keeps the drone above people's heads.

**Time estimates for the twin tests (YOLO11m, GPU env):** control sweep 6 settings x 2 clips ~45 min on charger / ~65 min on battery;
gallery 2 x 3 clips ~25 / ~35 min; search 2 x 2 clips ~15 / ~20 min. All together in parallel ~1.5 h on charger (~2 h+ on battery).
