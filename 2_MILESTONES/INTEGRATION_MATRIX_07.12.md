**Flight day = one menu: `FLIGHT_DAY.bat` + `2_MILESTONES/FLIGHT_DAY_SIMPLE_PLAN.md` (RUN A = today's version, RUN B = `1_CODE/flight_profile_B.txt`).**

# Is everything integrated and working together? (7.12, Dareen) - checked in the code, not from memory

Flights run **`AUTO_TESTS.bat` -> `session.py --auto --model yolo11m.pt`**. `m06_follow.py` = one live test at a time;
`twin.py` = offline tests on recorded video. Legend: ON = active in a normal flight, off = coded, needs a switch,
- = not in this program. "Tested" says HOW it was checked.

| part | session.py (AUTO_TESTS) | m06_follow.py | twin.py | tested how |
|---|---|---|---|---|
| YOLO11m detection | ON | `--model` | `--model` | 403 hand-labelled frames, paired test |
| BoT-SORT tracker (Kalman + camera-motion comp.) | ON | ON | ON | 6 trackers vs hand labels |
| Turban colour, indoor range (hue 0-8) | ON | ON | `--turban indoor8` | twin indoor 44 -> 73 %, outdoor unchanged |
| Clothes learned at take-off (turban + clothes score) | ON | `--colour` | `--colour` | twin, hand labels |
| **Appearance gallery** (20 views, Team A idea, learned only while the turban confirms) | off `--gallery` | - | off `--gallery` | smoke test only - **twin test pending** |
| Guarded ID switch (1 s + margin) | ON | ON | ON | red-shirt clip: switches 10 -> 3 |
| Re-lock by position + old number back + re-confirm only with others | ON | ON | ON | twin indoor 29 -> 44 % |
| States FOLLOWING / UNSURE / LOST | ON | ON | ON | flights 25.11 |
| Yaw P controller (dead band, rate limit) | ON | ON | ON | flights: every turn the right way |
| **PD** (`--kd`) | off | off | off | smoke test only - **twin test pending** |
| **Position smoothing** (`--smooth`) | off | off | off | smoke test only - **twin test pending** |
| Delay prediction (Smith, `--predict`) | off (**added to session 7.12**) | off | off | twin only; old twin numbers used the wrong clock (fixed 7.12) |
| Edge boost (`--edge-extra`) | off (**added to session 7.12**) | off | off | twin 20.11 clip: no gain -> R5 on flight day |
| Search < 2 s (slow turn toward her side) | ON | - (not sent) | ON | twin |
| **Search when LOST** (one full turn on the spot) | off `--search-lost` | off | off | smoke test only - **twin test pending** |
| **Distance PD** (`--kd-fwd`, smoothed height first) | off (session) | - | - (no forward model) | synthetic check: brakes earlier when she walks closer; tune in flight |
| Distance (forward/back, P on box height) | ON in FOLLOW/SIDE/ORBIT | `--forward` | - (twin has no forward model) | flights: stops at target size |
| Side slide / orbit | ON in SIDE / ORBIT steps | `--side` | `--side` | flights 25.11 (SIDE 13 direction changes/min) |
| People-close hold (only turning allowed) | ON | - | - | in code; seen in simulator run |
| Battery stop 30 % | ON | ON | ON (model) | flights 25.11 |
| **Frozen-picture hover** | ON | ON | - | offline 17/17, 0 false stops; live check R7 |
| FORCE_LAND.bat | ON | ON | - | flown 12.11 + 25.11 |
| Voice commands to the user | ON | - | - | flights 25.11 |
| Camera tilt (`gimbal.py`) | FROM ABOVE step (-30 deg, then level) | - | - | table test 25.11; portrait layout only |
| **Camera auto-tilt in 8-deg steps** (`--auto-tilt`, sticks released while the handle is dragged) | off (session) | - | - | simulator: runs; **ground check G2 on the flight screen first** |
| Clean video for tracker re-runs (R1) | ON (**added to session 7.12** - before it was only in m06_follow) | ON | - | simulator run 7.12: `session_..._raw.mp4` written |
| Logs (CSV per frame + events) | ON | ON | CSV | - |

## What was NOT integrated before today (fixed 7.12)
1. **The clean video was saved only by `m06_follow.py`, not by `session.py`** - the program the flights actually use. R1 (tracker test
   on real flight footage) would have had no clean video. Fixed and checked in the simulator.
2. `--predict` and `--edge-extra` existed only in `m06_follow.py` / `twin.py`; R5 needs them in AUTO_TESTS. Added (off by default).
3. The twin passed the computer clock to the controller (prediction / PD / search timers wrong when the twin is slower than real time). Fixed.

## Do they work TOGETHER?
- **Code level - yes:** simulator run 7.12 of `session.py` with PD + smoothing + search + gallery + prediction all on went through every
  test step, no error, both videos saved. That proves they run together, not that they help together.
- **Effect level - not yet measured.** New `twin.py --sweep-combo`: all off vs all on, and all on minus one at a time (shows which part
  helps or hurts in the mix). Runs with the other pending twin tests after the meeting, on charger (~25 min extra per clip on charger,
  ~35 on battery).
- **What the twin cannot check:** distance control, side slide, gimbal, people-close hold, voice - only a flight shows those.

## Ideas checked and NOT added (with the reason)
| idea | decision | why |
|---|---|---|
| Gimbal follows the user up/down all the time | **changed 7.12: coded as STEP tilt** (`--auto-tilt`) | continuous tracking is impossible with a 1.5 s screen drag and no angle read-back; steps of 8 deg, max one per 4 s, -60..+10 deg, sticks released during the drag (no touch conflict). Needs G2 (tilt works on the flight screen) |
| PD on distance too | **changed 7.12: coded** (`--kd-fwd`) | the height is smoothed first (steps make it jump), then D; can only be tested in flight (RUN B) |
| Team A's "distance to the predicted spot" for long gaps | partly | we use position only for < 1 s (re-lock); for longer gaps a stranger can be standing there, so turban + clothes/gallery decide |
| Climb to search | ask Gabi | safety indoors and near people; yaw-only search is coded instead |

## Turning switches on for flights (decision rule)
An "off" part is switched ON in `AUTO_TESTS.bat` only if the twin shows a clear gain (>= +5 points FOLLOWING on 2 clips, or fewer
direction changes at equal following), 0 wrong-person frames on the labelled clips, and no harm in `--sweep-combo`.
