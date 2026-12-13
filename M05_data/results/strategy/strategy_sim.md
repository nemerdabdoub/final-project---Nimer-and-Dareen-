# Which camera strategy loses the user least? (simulation, 13.12)

SIMULATION = estimated, not flown. Same walks + same random seeds for every strategy (20 seeds each).
Measured inputs: delay 0.55 s, switch 2.7 s, search turn 22.0 deg/s, HFOV 76.1, detection front 99% / above 92%. Estimated: VFOV 44.0, top speed (swept), misses in runs of ~3 s.
VALIDATION (sim vs flight): user standing still under the drone, strategy A -> see the line below; flown 9.12 15:18 = 99.7 %.
'followed' = % of the 60 s the drone had the user (the number our flights report as FOLLOWING).

- **Validation:** stand still under the drone, A: simulated **94.9 %** vs flown **99.7 %** (9.12, Dareen).

## Slide speed 0.8 m/s (main case)

| walk | speed m/s | A fixed -90 | B fixed -60 | C two views | D two views + search turn | E two views + go to predicted |
|---|---|---|---|---|---|---|
| toward_under_past | 0.6 | 89 % / 1.1 | 27 % / 3.0 | 66 % / 2.8 | 66 % / 2.8 | 35 % / 3.0 |
| toward_under_past | 1.2 | 46 % / 4.8 | 38 % / 4.1 | 37 % / 4.0 | 37 % / 4.0 | 40 % / 7.7 |
| away_and_back | 0.6 | 88 % / 1.0 | 40 % / 3.0 | 37 % / 3.1 | 39 % / 3.2 | 64 % / 2.6 |
| away_and_back | 1.2 | 37 % / 7.5 | 40 % / 4.0 | 39 % / 4.0 | 39 % / 4.0 | 44 % / 9.8 |
| out_side_and_back | 0.6 | 93 % / 1.0 | 29 % / 3.0 | 68 % / 2.7 | 67 % / 2.9 | 38 % / 3.0 |
| out_side_and_back | 1.2 | 94 % / 1.1 | 33 % / 6.0 | 59 % / 9.5 | 60 % / 9.3 | 57 % / 10.4 |
| free | 0.8 | 85 % / 1.3 | 48 % / 1.6 | 59 % / 1.8 | 60 % / 2.4 | 64 % / 2.0 |
| free | 1.2 | 48 % / 3.2 | 35 % / 3.1 | 35 % / 2.7 | 41 % / 3.0 | 52 % / 3.9 |
| **mean of all walks** | | **72 % / 2.6** | **36 % / 3.5** | **50 % / 3.8** | **51 % / 4.0** | **49 % / 5.3** |

Cells: followed % / losses per run.  Re-acquire median (s): A 5.5, B 13.3, C 10.4, D 8.0, E 6.7.  Losses never recovered per run: A 0.4, B 0.8, C 0.4, D 0.4, E 0.5.

## Slide speed 0.5 m/s (sensitivity)

| walk | speed m/s | A fixed -90 | B fixed -60 | C two views | D two views + search turn | E two views + go to predicted |
|---|---|---|---|---|---|---|
| toward_under_past | 0.6 | 66 % / 3.3 | 27 % / 3.0 | 42 % / 4.9 | 65 % / 2.9 | 43 % / 4.2 |
| toward_under_past | 1.2 | 47 % / 4.5 | 38 % / 4.1 | 37 % / 4.0 | 37 % / 4.0 | 33 % / 7.8 |
| away_and_back | 0.6 | 68 % / 2.6 | 40 % / 3.0 | 37 % / 3.1 | 30 % / 3.0 | 50 % / 4.0 |
| away_and_back | 1.2 | 37 % / 7.8 | 40 % / 5.0 | 39 % / 5.0 | 39 % / 5.0 | 44 % / 9.8 |
| out_side_and_back | 0.6 | 93 % / 1.1 | 30 % / 3.0 | 52 % / 4.0 | 67 % / 2.9 | 52 % / 5.0 |
| out_side_and_back | 1.2 | 93 % / 2.6 | 35 % / 6.0 | 35 % / 6.0 | 37 % / 5.8 | 45 % / 8.7 |
| free | 0.8 | 55 % / 2.5 | 53 % / 2.3 | 55 % / 2.5 | 60 % / 2.6 | 61 % / 2.7 |
| free | 1.2 | 42 % / 3.8 | 31 % / 3.2 | 38 % / 4.0 | 43 % / 4.2 | 44 % / 4.4 |
| **mean of all walks** | | **63 % / 3.5** | **37 % / 3.7** | **42 % / 4.2** | **47 % / 3.8** | **47 % / 5.8** |

Cells: followed % / losses per run.  Re-acquire median (s): A 5.6, B 11.9, C 8.9, D 9.1, E 4.8.  Losses never recovered per run: A 0.4, B 0.8, C 0.6, D 0.6, E 0.5.

## Slide speed 1.2 m/s (sensitivity)

| walk | speed m/s | A fixed -90 | B fixed -60 | C two views | D two views + search turn | E two views + go to predicted |
|---|---|---|---|---|---|---|
| toward_under_past | 0.6 | 91 % / 1.1 | 27 % / 3.0 | 67 % / 2.7 | 67 % / 2.7 | 35 % / 3.0 |
| toward_under_past | 1.2 | 46 % / 4.8 | 38 % / 4.1 | 37 % / 4.0 | 37 % / 4.0 | 43 % / 7.7 |
| away_and_back | 0.6 | 88 % / 0.9 | 40 % / 3.0 | 37 % / 3.1 | 40 % / 3.2 | 64 % / 2.6 |
| away_and_back | 1.2 | 37 % / 7.5 | 39 % / 4.0 | 39 % / 4.0 | 39 % / 4.0 | 45 % / 8.8 |
| out_side_and_back | 0.6 | 93 % / 1.0 | 29 % / 3.0 | 68 % / 2.6 | 68 % / 2.8 | 38 % / 3.0 |
| out_side_and_back | 1.2 | 94 % / 1.1 | 33 % / 6.0 | 56 % / 9.6 | 57 % / 9.3 | 55 % / 10.4 |
| free | 0.8 | 85 % / 1.1 | 51 % / 1.6 | 60 % / 1.8 | 61 % / 2.2 | 70 % / 2.2 |
| free | 1.2 | 51 % / 3.1 | 30 % / 2.6 | 33 % / 2.5 | 42 % / 3.0 | 63 % / 4.0 |
| **mean of all walks** | | **73 % / 2.6** | **36 % / 3.4** | **50 % / 3.8** | **51 % / 3.9** | **52 % / 5.2** |

Cells: followed % / losses per run.  Re-acquire median (s): A 5.7, B 13.6, C 10.9, D 8.3, E 6.6.  Losses never recovered per run: A 0.4, B 0.8, C 0.4, D 0.4, E 0.5.

## How much does the answer depend on YOLO seeing the user from above? (top speed 0.8 m/s)

| YOLO sees him from above (share of time) | A fixed -90 | B fixed -60 | C two views | D two views + search turn | E two views + go to predicted |
|---|---|---|---|---|---|
| 97% | 76 % | 37 % | 52 % | 53 % | 51 % |
| 92% | 69 % | 37 % | 50 % | 51 % | 50 % |
| 70% | 49 % | 37 % | 41 % | 43 % | 41 % |
| 40% | 35 % | 37 % | 35 % | 38 % | 36 % |
| 20% | 25 % | 37 % | 31 % | 33 % | 33 % |

92 % = Dareen from above (9.12). 20-40 % = Nimer from above (9.12: 0-41 %). Mean followed % over all 8 walks.

