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
