# UPDATE 13.12 afternoon - review round 3 (Gemini + ChatGPT on the v2 results)
- **'In view %' flatters a wide camera.** New baselines A0/B0 = the drone NEVER moves, and a real following metric = **user kept
  within 1 m** of the spot the camera holds him: hover-only 23 %, all strategies 20-29 % (as flown, 0.09 m/s). B's +20 'in view'
  was coverage, not following. **At the flown speed, following adds almost nothing - speed first is confirmed.**
- VIS_MIN 0.2 = CALIBRATED on both step tests (in-sample), not an independent check. Clean check later from the 9.12 videos.
- Speed test S: pulses 1.5 s were too short for the lag -> now 3 s each (session.py), 3 m free on every side.
- Guiding idea (both): the drone AHEAD of the user, camera -60 looking back, turning fast, short forward bursts, waits instead of
  backing. Start the guidance part now in parallel (user position -> RRT* path -> voice), first with a still camera.

# UPDATE 13.12 midday - SIMULATION v2 (after 2 external AI code reviews) - REPLACES the v1 conclusions below

**v1 was wrong in its main conclusion.** Two AI reviewers (ChatGPT, Gemini) read the code; we checked every claim and rebuilt the
simulation (`1_CODE/view_strategy_sim.py` v2, table `M05_data/results/strategy/strategy_sim.md`). Two new MEASUREMENTS from our
own 9.12/10.12 flights decided most of it:
- **YOLO gaps (614 gaps, 28 flights): median 0.12 s, 80 % < 0.5 s** (v1 guessed 3 s blind runs).
- **Overhead slide speed at the flight's max stick 0.15: ~0.09 m/s** (9.12 videos, 60 cm tiles; v1 assumed 0.8 m/s = 9x too fast).
- Physics fixed: head/body projection (pinhole, VFOV 47.5 from HFOV 76.1), real overhead controller, speed lag, delayed
  picture only, same blind budget for all, fair start, 4 grace times, longest loss, 95 % intervals.

**Validation on 3 flown points (9.12, ~2.2 m, A):** stand 99.7 % -> sim 99.5 % (calibration); Dareen 40 cm steps 92-100 % ->
sim 99.6 %; Nimer 55 cm steps 12-30 % -> sim 18.8 %. Needed one calibrated value: YOLO must see >= 20 % of the body box
(0.5 gave 9 % on Dareen's steps). Sharp edge: 0.15 or 0.25 break the Nimer match -> the model is right in mechanism
(he steps out of view faster than the drone slides) but fragile in that one number.

**Results (simulation, estimated):**
1. **With the drone as flown (0.09 m/s), every strategy loses a WALKING user most of the time** (32-59 %). Fixed -60 with
   turning (B) is best (+20 points vs straight down, 95 % interval +18..+22) because TURNING is fast (~22-30 deg/s) while
   SLIDING is 0.09 m/s. Straight down (A) is worst. **v1's "straight down wins" came from the 0.8 m/s guess.**
2. **The biggest lever is the slide speed, not the camera:** at 0.6 m/s straight down jumps to 74 % and becomes best
   (if YOLO from above >= 92 %); at 0.3 m/s it is not enough (47 %). Unknown: stick -> speed above 0.15, and the lag
   (lag 0.7 s instead of 0.4 drops A from 74 to 50 %).
3. Two views lose with the 2.7 s switch; with a 1 s switch the predictive two-view (C2) reaches 78 %, with 0.5 s ~76-79 %.
4. -75 fixed sits between (43 % as flown, 58 % at 0.6 m/s). Prediction when lost adds only ~2 points.
5. Higher (4 m) helps every strategy in the sim, but YOLO at 4 m is NOT modelled (9.12 Nimer high: worse).

**What it means for 16.12:** the one measurement that decides the camera strategy = **stick -> speed (locked test C3:
stick 0.15 / 0.25 / 0.4, 2 s each, tiles on the side video) + the lag**. Expect test 4 WALK straight down at the flown
max stick to lose a walking user (sim ~20-40 %) - that is a known speed limit, not a tracker bug.
Honest status: simulation only; validated on 3 still/step flights, not yet on walking flights (16.12 gives those).

---

# Which camera strategy loses the user least? - simulation 13.12 (Dareen)

Script `1_CODE/view_strategy_sim.py` (~2 min). Tables: `M05_data/results/strategy/strategy_sim.md`, figure `strategy_sim.png`.
**SIMULATION = estimated, not flown.** Wednesday 16.12 checks it (tests 1-3 = A, test 6 = B's eyes, test 7 = D, test 2 = height).

## What was compared (same walks, same random seeds = fair)
| | Strategy |
|---|---|
| A | camera fixed -90 (straight down), drone slides any way to keep the user under it |
| B | camera fixed -60 (down + ahead), drone turns and flies forward, never back |
| C | TWO VIEWS -60 <-> -90, the REAL state machine (`twoview.py`), 2.7 s per switch |
| D | C + search turn toward his side (= test 7 as it will fly) |
| E | C + move toward his PREDICTED place (last place + last speed); blind moves only inside 0.5 m |

8 walks x 20 seeds: toward/under/past, away and back, out to the side and back, free walk; slow 0.6 and normal 1.2 m/s.
Measured inputs: delay 0.55 s, switch 2.7 s, search 22 deg/s, HFOV 76.1, YOLO front 99 % / above 92 % (Dareen 9.12).
Estimated: VFOV 44, drone top speed 0.8 m/s (swept 0.5 / 1.2), follow gain 1/s, YOLO misses come in runs of ~3 s.

**Validation:** user standing still under the drone, A: simulated 94.9 % vs flown 99.7 % (9.12 15:18) -> the model is a bit pessimistic.

## Results (mean % of the 60 s the user was followed, 8 walks)
| YOLO sees him from above | A fixed -90 | B fixed -60 | C two views | D + search | E + predict |
|---|---|---|---|---|---|
| 97 % | **76** | 37 | 52 | 53 | 51 |
| 92 % (Dareen, 9.12) | **69** | 37 | 50 | 51 | 50 |
| 70 % | **49** | 37 | 41 | 43 | 41 |
| 40 % (Nimer-like, 9.12: 0-41 %) | 35 | 37 | 35 | **38** | 36 |
| 20 % | 25 | **37** | 31 | 33 | 33 |

## What it says (simple words)
1. **If YOLO sees the user well from above (>= 70 %), the camera fixed straight down (A) is clearly best** (69-76 % vs ~50 %).
   Straight down sees all around the drone and it can slide any way; the two views lose 2.7 s per switch and at -60 cannot back.
2. **If YOLO is weak from above (Nimer, ~20-40 %), all strategies are poor (31-38 %)** and -60 (B) is no worse than the rest.
   The real fix there is detection (turban-first = test 8, top-view YOLO training), not the camera strategy.
3. **Two views (C/D/E) never won.** They are always in the middle. The search turn (D) adds 1-3 points; going to the predicted
   place (E) helps when he walks away slowly (+27 points on that walk) but hurts on others - no clear gain. -> E is NOT built for now.
4. **Normal walking (1.2 m/s) beats every strategy (~40 %)**: the drone (~0.8 m/s, estimated) is slower than a walker. This is a
   physics limit, not a camera problem. For the guiding task it is fine: the user follows the DRONE, so he walks at its pace.

## What changes because of it
- Wednesday: tests 1-3 (A) stay first. Test 7 (two views) stays but only as a CHECK of this simulation (does it really give ~50 %?),
  not as the expected winner. If tests 1-3 show YOLO >= 70 % for the user from above -> keep the camera straight down for following.
- Two views remain useful for one thing the simulation does not score: YOLO from the front is better for a user that is weak from above
  (test 6 measures it). Decide after Wednesday with both numbers.

## Limits (what an examiner will ask)
2D only, no wind; walker paths are scripted; drone top speed and follow gain are estimated (swept 0.5-1.2 m/s: A wins in all);
detection modelled as GOOD/BLIND runs, tuned only by the share of time; one validation point (still user, A). The flight on 16.12
adds validation points for A (tests 1-3), height (test 2), B's detection (test 6) and D (test 7).

## Extra checks (same simulation, 12 seeds, 13.12 night)
- **Switch time is the bottleneck of the two views:** 2.7 s -> C/D/E 50-51 %; 1.0 s -> C 62, D 63, **E 72 %** (beats A 69 %); 0.5 s -> ~70 %.
  So predicting where he went (the industry method) pays off only with a fast camera. Next: does DJI Fly have a gimbal speed setting?
- **More freedom for E** (blind budget 2-5 m, top speed 1.5-3 m/s) with the 2.7 s switch: no gain (49-52 %). The camera, not the drone, limits E.
- **Height (straight down, normal walking 1.2 m/s, same YOLO assumed):** 2 m 41 %, 3 m 55 %, 4 m 68 %, 5 m 77 %. Not included: YOLO gets
  worse higher (9.12: better at 2.1 m than at 3 m) -> test 2 STAND HIGH measures that side.
