# Which camera strategy loses the user least? Simulation v2 (13.12, after two external code reviews)

SIMULATION = estimated, not flown. Same walks + same random seeds for every strategy. Main case = the drone AS FLOWN: max stick 0.15 -> ~0.09 m/s (measured 13.12), height 3.0 m, VFOV 47.5 (from HFOV 76.1), delay 0.55 s, switch 2.7 s, YOLO gaps measured (565 gaps <= 3 s, median 0.10 s). Estimated: speed lag 0.4 s, speed above stick 0.15 (linear guess, swept).
'followed' = % of the time the controller had a fresh picture of him within the grace (1 s = main).

## Validation (sim vs flown, 9.12, camera straight down, ~2.2 m, strategy A as flown)

| case | flown (FOLLOWING per frame) | simulated grace 0 / 1 s |
|---|---|---|
| stand | 99.7 % (15:18) | 99.5 / 99.9 % |
| steps_40cm | 92 % (13:56), 100 % (14:53, 15:07), Dareen | 99.6 / 99.9 % |
| steps_55cm | 12-30 % (16:26/16:28, Nimer, other room) | 18.8 / 20.6 % |

Stand still set P_SEEN (calibration, not a check). The two step tests are the real check: nothing was tuned on them.

## Main case: the drone as flown (max stick 0.15 = ~0.09 m/s), 20 seeds x 12 walks

| strategy | followed % grace 0 / 0.5 / 1 / 2 s | vs A (grace 1 s), 95 % interval | losses/min | longest loss s | losses back <= 5 s % | head in picture % | switches | **kept within 1 m %** |
|---|---|---|---|---|---|---|---|---|
| A0 -90 HOVER ONLY | 31 / 35 / 39 / 46 | -1.1 [-1.4, -0.9] | 4.4 | 16.0 | 23 | 57 | 0.0 | **23** |
| B0 -60 HOVER ONLY | 44 / 48 / 52 / 59 | +12.3 [+11.0, +13.5] | 4.5 | 12.1 | 33 | 52 | 0.0 | **23** |
| A -90 | 32 / 36 / 40 / 47 | - | 4.3 | 15.9 | 20 | 59 | 0.0 | **26** |
| A2 -90 +predict | 34 / 38 / 42 / 49 | +1.9 [+1.6, +2.2] | 4.5 | 15.4 | 22 | 53 | 0.0 | **27** |
| F -75 | 35 / 39 / 43 / 51 | +3.6 [+3.0, +4.2] | 4.6 | 15.0 | 21 | 58 | 0.0 | **26** |
| B -60 turn | 52 / 56 / 59 / 66 | +19.8 [+17.8, +21.9] | 4.2 | 12.1 | 46 | 43 | 0.0 | **24** |
| B2 -60 slide | 47 / 52 / 56 / 64 | +16.3 [+14.0, +18.7] | 5.2 | 13.5 | 58 | 48 | 0.0 | **20** |
| C two views | 43 / 48 / 52 / 61 | +12.5 [+10.3, +14.9] | 5.1 | 12.3 | 45 | 46 | 4.8 | **27** |
| C2 two views predictive | 40 / 45 / 50 / 59 | +10.1 [+7.5, +12.8] | 5.6 | 12.5 | 50 | 38 | 5.4 | **26** |
| D two views + search | 39 / 44 / 48 / 56 | +8.5 [+6.5, +10.6] | 4.9 | 14.6 | 40 | 45 | 4.7 | **22** |
| E two views + predict | 44 / 49 / 53 / 62 | +13.7 [+11.2, +16.2] | 5.0 | 12.0 | 45 | 47 | 5.0 | **29** |

### Per walk (followed %, grace 1 s)

| walk | speed m/s | A0 | B0 | A | A2 | F | B | B2 | C | C2 | D | E |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| toward_under_past | 0.6 | 31 | 30 | 33 | 36 | 29 | 48 | 48 | 30 | 30 | 35 | 29 |
| toward_under_past | 1.2 | 42 | 42 | 44 | 47 | 41 | 38 | 34 | 37 | 41 | 37 | 37 |
| away_and_back | 0.6 | 43 | 66 | 43 | 43 | 48 | 57 | 57 | 70 | 72 | 74 | 64 |
| away_and_back | 1.2 | 41 | 58 | 40 | 40 | 44 | 43 | 53 | 52 | 50 | 52 | 53 |
| out_side_and_back | 0.6 | 69 | 76 | 69 | 69 | 70 | 100 | 74 | 71 | 54 | 71 | 74 |
| out_side_and_back | 1.2 | 74 | 79 | 73 | 72 | 74 | 95 | 74 | 60 | 58 | 63 | 60 |
| free | 0.6 | 19 | 29 | 19 | 21 | 21 | 65 | 46 | 50 | 46 | 52 | 54 |
| free | 1.2 | 23 | 38 | 23 | 23 | 26 | 52 | 44 | 50 | 40 | 44 | 51 |
| corridor_turn | 0.6 | 22 | 38 | 24 | 26 | 30 | 43 | 44 | 32 | 30 | 21 | 33 |
| corridor_turn | 1.2 | 26 | 39 | 27 | 30 | 32 | 30 | 24 | 32 | 18 | 24 | 29 |
| stop_and_go | 0.6 | 37 | 66 | 42 | 45 | 52 | 72 | 87 | 83 | 85 | 68 | 84 |
| stop_and_go | 1.2 | 37 | 64 | 40 | 46 | 52 | 71 | 89 | 61 | 74 | 37 | 75 |

A0 / B0 = the drone does not move at all (baseline). 'kept within 1 m' = he is within 1 m of the spot where this
camera holds him = real following (review 3: 'in view %' also rewards a wide view + the user walking back into it).


## How much of the body YOLO needs to see (VIS_MIN, calibrated 0.2 - the step validation is sensitive to it) (8 seeds, followed % grace 1 s)

| VIS_MIN | A0 | B0 | A | A2 | F | B | B2 | C | C2 | D | E |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.15 | 40 | 54 | 42 | 44 | 46 | 65 | 61 | 55 | 52 | 55 | 55 |
| 0.2 | 38 | 52 | 40 | 42 | 43 | 60 | 56 | 52 | 50 | 49 | 53 |
| 0.3 | 33 | 48 | 36 | 37 | 39 | 51 | 48 | 45 | 44 | 39 | 47 |

## Top speed: raise the max stick (with the gain). Speed above stick 0.15 NOT measured (linear guess) (8 seeds, followed % grace 1 s)

| top m/s | A0 | B0 | A | A2 | F | B | B2 | C | C2 | D | E |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.09 | 38 | 52 | 40 | 42 | 43 | 60 | 56 | 52 | 50 | 49 | 53 |
| 0.30 | 38 | 52 | 47 | 49 | 47 | 58 | 58 | 51 | 52 | 52 | 50 |
| 0.60 | 38 | 52 | 74 | 75 | 58 | 57 | 61 | 52 | 46 | 55 | 54 |
| 1.00 | 38 | 52 | 72 | 73 | 68 | 56 | 61 | 44 | 43 | 49 | 44 |

## YOLO in view from above (Dareen good light 99.7 %; Nimer 9.12 much lower) - top speed as flown (8 seeds, followed % grace 1 s)

| P above | A0 | B0 | A | A2 | F | B | B2 | C | C2 | D | E |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 99.7% | 38 | 52 | 40 | 42 | 43 | 60 | 56 | 52 | 50 | 49 | 53 |
| 92.0% | 38 | 52 | 39 | 41 | 43 | 60 | 56 | 51 | 50 | 48 | 52 |
| 70.0% | 36 | 52 | 37 | 39 | 41 | 60 | 56 | 49 | 49 | 46 | 51 |
| 40.0% | 33 | 52 | 34 | 35 | 40 | 60 | 56 | 47 | 48 | 44 | 49 |

## YOLO from above at top speed 0.6 m/s (8 seeds, followed % grace 1 s)

| P above | A0 | B0 | A | A2 | F | B | B2 | C | C2 | D | E |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 99.7% | 38 | 52 | 74 | 75 | 58 | 57 | 61 | 52 | 46 | 55 | 54 |
| 92.0% | 38 | 52 | 60 | 61 | 56 | 57 | 61 | 51 | 47 | 53 | 53 |
| 70.0% | 36 | 52 | 47 | 47 | 50 | 57 | 61 | 49 | 47 | 51 | 50 |
| 40.0% | 33 | 52 | 38 | 39 | 46 | 57 | 61 | 44 | 42 | 46 | 45 |

## Speed lag of the drone (estimated), top speed 0.6 m/s (8 seeds, followed % grace 1 s)

| tau s | A0 | B0 | A | A2 | F | B | B2 | C | C2 | D | E |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.2 | 38 | 52 | 76 | 76 | 74 | 60 | 60 | 55 | 57 | 54 | 57 |
| 0.4 | 38 | 52 | 74 | 75 | 58 | 57 | 61 | 52 | 46 | 55 | 54 |
| 0.7 | 38 | 52 | 50 | 52 | 55 | 59 | 61 | 52 | 46 | 54 | 53 |

## Height (YOLO assumed equally good at every height - NOT measured), top speed 0.6 m/s (8 seeds, followed % grace 1 s)

| height m | A0 | B0 | A | A2 | F | B | B2 | C | C2 | D | E |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 2.2 | 25 | 36 | 24 | 24 | 28 | 37 | 34 | 34 | 32 | 37 | 34 |
| 3.0 | 38 | 52 | 74 | 75 | 58 | 57 | 61 | 52 | 46 | 55 | 54 |
| 4.0 | 52 | 72 | 81 | 82 | 82 | 70 | 76 | 69 | 74 | 71 | 67 |

## Camera switch time (2.7 s measured), top speed 0.6 m/s (8 seeds, followed % grace 1 s)

| switch s | A0 | B0 | A | A2 | F | B | B2 | C | C2 | D | E |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 2.7 | 38 | 52 | 74 | 75 | 58 | 57 | 61 | 52 | 46 | 55 | 54 |
| 1.0 | 38 | 52 | 74 | 75 | 58 | 57 | 61 | 60 | 78 | 66 | 63 |
| 0.5 | 38 | 52 | 74 | 75 | 58 | 57 | 61 | 76 | 79 | 76 | 77 |
