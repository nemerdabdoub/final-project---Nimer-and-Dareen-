# Is our RRT* correct? Comparison with PythonRobotics RRT* (12.12)

Identical circle maps, step 0.5 m, safety 0.4 m, goal bias 10 %, same tries, same seeds. No smoothing.

| map | tries | planner | success | length median (m) | length vs A* | time median (s) | paths hitting an obstacle (1 cm check) |
|---|---|---|---|---|---|---|---|
| hall | - | A* (grid 0.1 m), same circle map | 1/1 | 18.66 | 1.00 | - | - |
| hall | 1500 | OURS (step 0.5) | 10/10 | 18.72 | 1.00 | 0.3 | 0 |
| hall | 1500 | PythonRobotics, step 0.5 (= ours) | 10/10 | 21.20 | 1.14 | 17.6 | 0 |
| hall | 1500 | PythonRobotics, step 1.5 (its rewire circle = ours) | 10/10 | 19.91 | 1.07 | 34.2 | 0 |
| maze | - | A* (grid 0.1 m), same circle map | 1/1 | 43.15 | 1.00 | - | - |
| maze | 4000 | OURS (step 0.5) | 10/10 | 44.41 | 1.03 | 0.7 | 0 |
| maze | 4000 | PythonRobotics, step 0.5 (= ours) | 5/10 | 46.62 | 1.08 | 68.4 | 0 |
| maze | 4000 | PythonRobotics, step 1.5 (its rewire circle = ours) | 10/10 | 44.77 | 1.04 | 131.2 | 0 |

Reference: A. Sakai et al., PythonRobotics, github.com/AtsushiSakai/PythonRobotics (MIT), PathPlanning/RRTStar. Algorithm: S. Karaman, E. Frazzoli, 'Sampling-based algorithms for optimal motion planning', IJRR 2011.
