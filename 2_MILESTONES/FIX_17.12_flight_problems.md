# Fixes for the 17.12 flight problems (Judaism & Archaeology building) - Nimer, 21.12

Work: Nimer Dabdoub (code, simulation, checks). The numbers it is built on (stick -> speed table, delay, problem list)
are Dareen Jubran's measurements (16.12 test S, 11.12 delay test, `4_DOCUMENTS/MINI_PRESENTATION_21.12.pptx`).
**Status: checked in a simulation and 21 offline checks. NOT flown. Not wired into `session.py` yet** (Dareen's 16-17.12
version of `session.py` is not in git; editing the old one would clash with hers).

## Problems seen on 17.12, and the cause I found
| # | problem (Dareen's slide) | cause | fix |
|---|---|---|---|
| 1 | Landing screen: taps ignored, landed by hand (2 of 5 flights said "Landing refused") | DJI Fly ignored the Land button or its Landing Protection refused. **The exact reason is in the phone screens saved in `3_EVIDENCE/2026-12-17/land_debug/` on Dareen's laptop; not checked yet** | `land_fallback.stick_land()`: when `land()` gives up, hold the LEFT STICK DOWN until the on-ground screen shows (only down, pauses if someone is under it, Esc stops it, gives up after 20 s) |
| 2 | 4P overshoot onto a table, 2nd run force-landed | The stick does not map to speed in a straight line. Measured 16.12: 0.15 -> 0.07 m/s, 0.25 -> 0.62, 0.40 -> 1.42. 4P allowed stick 0.35 = **about 1.1 m/s**; with the 0.55 s delay the drone is still pushing after it reached the user | `speed_ctrl.SpeedCtrl`: works in m/s, speed cap, brakes early |
| 3 | Walking: user rarely centred, lost 23 % | Small sticks (< 0.2) barely move the Neo, so a small push does nothing and a bigger one is already too fast | same controller: slow speeds are made with short pulses at stick 0.25; walk mode also moves at the user's own speed |
| 4 | Steps settle slowly (5.9 s, goal 3 s) | same as 3 | steps mode of the same controller |

## How the new controller works (`1_CODE/speed_ctrl.py`)
1. User offset in the picture -> metres on the head plane (calibrated focal length 690 px, height above the head).
2. Speed wanted = gain x distance (+ the user's own speed in walk mode), capped at `v_max`.
3. Speed -> stick with the inverse of the measured table. Speeds below ~0.6 m/s = pulses at stick 0.25 (the drone's
   speed-up lag smooths them into a slower average).
4. It keeps a model of the drone's speed from its own past commands (delay 0.55 s + lag ~0.6 s) and brakes, or pushes
   back, when the drone would slide past the user anyway.

## Simulation result (`1_CODE/speed_ctrl_sim.py` -> `M05_data/results/control/speed_ctrl_sim.md`)
Model from the measured table and delay; per run the true lag (0.4-0.9 s), the speed curve (70-130 %) and the height
above the head (1.0-2.5 m, = drone at ~2.7-4.2 m as flown) are drawn at random and the controller does not know them.
20 runs per row. **Estimated, not flown.** The 17.12 `--ovh-kd` and `--ovh-ff` are not in git, so the OLD rows are without them.

| test | OLD 17.12 setting | NEW (guessed height 1.5 m) | NEW + H from the screen (21.12) |
|---|---|---|---|
| Single steps: settled | 167/180 | 125/180 | **180/180** |
| Single steps: median settle time | 1.8 s | 2.9 s | **2.5 s** (goal 3 s) |
| Single steps: overshoot > 15 % | 120/180 | 7/180 | **1/180** |
| Slow walk 0.6 m/s: user within 0.5 m | 56-64 % | 76 % (walk mode, v_max 0.6) | **78 %** |
| Slow walk: overshoot when he stops, worst | 0.59-0.85 m | 0.59 m | 0.61 m |
| Normal walk 1.0 m/s: user in picture | 92 % (4P) | 100 % (v_max 1.2) | - |
| Normal walk: overshoot when he stops, median | 0.56 m (4P) | 0.94 m (v_max 1.2) | - |

**H matters most for the steps:** with a guessed height the step size in metres is wrong whenever the drone flies higher
or lower than guessed (125/180 settled); with the on-screen H every step settled. `SpeedCtrl.set_drone_height(H)` takes the
DJI Fly H (above the take-off point), subtracts the head height (1.65 m, set per user) and ignores impossible readings.

**On-screen speed (21.12, `1_CODE/screen_telemetry.py`):** reads H + vertical speed (Dareen's H line) and D + horizontal
speed (the line above: position ESTIMATED, check first with `python screen_telemetry.py <full-screen recording>`, which
also saves a picture with both boxes drawn). `SpeedCtrl.set_drone_speed(hs)` exists, but in the simulation it adds
nothing (steps settle 2.5 -> 2.3 s, overshoot 1 -> 2/180; slow walk within 0.5 m 78 -> 76 %): H already fixes most of the
model error, and the screen shows only the size of the speed, in 0.1 m/s steps. **Decision: do not steer with it; LOG it**
every flight, to check the drone model and the stick -> speed table at the real flight height.
Support for the stick landing: the 11.12 refusal pop-up says "Area under aircraft unsuitable for landing. **Control aircraft
to land** in safe area" (`settings_fullscreen.txt`) - DJI itself expects the pilot to land with the sticks.
**Live check by eye:** `python speed_ctrl_live.py` - you move the user with the mouse, OLD rule (left) and NEW (right) follow.
**Physics limit:** stopping takes about speed x (0.55 s delay + ~0.6 s lag). At 1 m/s that is ~1 m past the user, whatever
the controller. So: steps mode for Gabi's ladder; walk mode with v_max 0.6 in low rooms (user walks slowly); v_max 1.2
only in a big empty hall. For guiding this is fine: the user walks at the drone's pace.

## To plug it in (Dareen's `session.py`, 3 small changes)
1. At the start of an ABOVE test: `from speed_ctrl import SpeedCtrl` and
   `sc = SpeedCtrl(v_max=0.5)` (steps / stand) or `SpeedCtrl(v_max=0.6, match_walk=True)` (walk); `sc.head_m = <user's turban height>`.
   Where `session.py` reads `h_now = drone.height()` (~every 30 frames, full screen only), add `sc.set_drone_height(h_now, t)`.
2. Replace the two `ovh_push` lines (git version: lines 751-754) with
   `side, fwd, info = sc.step(t, (tgt[0] + tgt[2]) / 2 / W, (tgt[1] + tgt[3]) / 2 / H, W)`, and call
   `sc.step(t, None, None)` on frames without a target (keeps its model of the drone's speed right). Log `info`.
3. In `land_after_touch()` (git version: line 361), before saying "Land by hand": `r = stick_land(drone,
   clear_below=lambda: not under_now())` and say "Land by hand" only if that also fails.
A flag (e.g. `--speed-ctrl`) keeps the old rule as the default until it has flown.

## First flight check (before any test uses it)
1. Stick landing: ~1 m high, nobody under, phone in hand: force the fallback once. Pass = lands by itself.
2. Steps, steps mode: test 3 (9 steps). Pass = >= 8/9 settled, median <= 3 s, no overshoot > 15 %.
3. Slow walk, v_max 0.6: test 4 with a slow walk. Pass = better than 68 % following, no hit / hand landing.
Side video every time.

## Open
- Read the 17.12 `land_debug` screens (Dareen's laptop) to know WHY DJI refused.
- Check in the DJI Neo / DJI Fly manual that holding the left stick down lands it when Landing Protection refuses.
- The stick -> speed table was measured once, at ~1.5 m; repeat at the flight height (~3 m).
