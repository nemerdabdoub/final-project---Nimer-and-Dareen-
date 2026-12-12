# Path planning step 3 (12.12): speed-ups + moving people

Same code and maps as step 1 (`rrt_star_sim.py`). Pure Python, Dareen's laptop CPU.

## A. Speed-ups (same maps as step 1, 100 seeds)

| map | planner | success | time median (ms) | worst 95 % (ms) | length median (m) | length vs A* |
|---|---|---|---|---|---|---|
| hall | RRT + smoothing | 100/100 | 14 | 39 | 18.72 | 1.00 |
| hall | RRT* 0.3 s + smoothing | 100/100 | 133 | 173 | 18.35 | 0.99 |
| maze | RRT + smoothing | 100/100 | 150 | 205 | 48.91 | 1.10 |
| maze | RRT* 0.3 s + smoothing | 100/100 | 1347 | 1925 | 45.59 | 1.02 |

## B. Moving people in the hall (2 people walking across, 30 seeds)

Loop every 0.5 s; user walks 1.0 m/s; path ahead checked 3.0 m; person = 0.3 m body + 0.4 m safety + 0.5 m walking room.

| planner | reached target | runs with a touch (< 0.6 m) | closest to a person (min / median, m) | replans per run (median) | replan time median (ms) | replan worst 95 % (ms) | over 1 s | waiting (s, median) | time to target (s, median) |
|---|---|---|---|---|---|---|---|---|---|
| A* | 30/30 | 7/30 | 0.17 / 0.97 | 12 | 47 | 89 | 0/408 | 0.0 | 18.5 |
| RRT + smoothing | 30/30 | 3/30 | 0.25 / 1.01 | 4 | 91 | 234 | 0/162 | 0.0 | 19.2 |
| RRT* 0.3 s + smoothing | 30/30 | 6/30 | 0.06 / 0.95 | 3 | 341 | 379 | 0/145 | 0.0 | 18.5 |
| A* + PREDICT + give way | 30/30 | 0/30 | 0.75 / 0.87 | 11 | 49 | 88 | 0/422 | 0.5 | 20.5 |
| RRT + smoothing + PREDICT + give way | 30/30 | 0/30 | 0.75 / 1.44 | 2 | 158 | 348 | 0/113 | 0.0 | 20.8 |
| RRT* 0.3 s + smoothing + PREDICT + give way | 30/30 | 0/30 | 0.77 / 1.41 | 2 | 361 | 481 | 0/128 | 0.0 | 21.0 |

Example run: `rrt_replan_example.gif` (RRT* 0.3 s + smoothing + predict + give way, seed 3).

PREDICT (fix 12.12): each person blocks the strip from where they are to where they will be in 1.5 s (body + safety), instead of a circle where they stand now. GIVE WAY: if that strip reaches the user, the user steps 0.5 m (or 0.25 m) in whichever of 8 directions is free and farthest from every person's strip (or stands) and the path is planned again.
