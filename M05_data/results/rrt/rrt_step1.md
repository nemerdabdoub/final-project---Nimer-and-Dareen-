# Path planning in simulation, step 1 (12.12): RRT vs RRT* vs A*

2D maps in metres, safety distance 0.4 m from every obstacle, step 0.5 m, goal bias 10 %, both give up after 6000 tries without a path; RRT stops at its first path, RRT* keeps improving for 1500 more tries. 100 random seeds per planner and map, pure Python on Dareen's laptop (CPU, one core).

| map | planner | success | first path, median (ms) | total time median (ms) | total worst 95 % (ms) | length median (m) | length vs A* |
|---|---|---|---|---|---|---|---|
| hall | A* (grid 0.1 m) | 1/1 (fixed) | 42 | 42 | 42 | 18.63 | 1.00 |
| hall | RRT | 100/100 = 100 % | 14 | 14 | 57 | 21.95 | 1.18 |
| hall | RRT* | 100/100 = 100 % | 102 | 932 | 1303 | 19.08 | 1.02 |
| maze | A* (grid 0.1 m) | 1/1 (fixed) | 133 | 133 | 133 | 44.55 | 1.00 |
| maze | RRT | 100/100 = 100 % | 1035 | 1035 | 1393 | 56.21 | 1.26 |
| maze | RRT* | 100/100 = 100 % | 1556 | 2489 | 2915 | 46.51 | 1.04 |

Length vs A*: 1.00 = as short as the grid search; A* itself is a little long (45-degree grid steps), so a smooth RRT* path can come out below 1.00.
Pictures: `rrt_hall.png`, `rrt_maze.png` (grey = obstacle, light grey = safety distance, seed 0).
Not yet: moving obstacles + replanning time (step 3), a real map from our drone's top view (step 2).
