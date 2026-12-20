# Old overhead rule vs new speed controller (simulation, 21.12, Nimer)

Model from measured numbers: stick -> speed (Dareen 16.12, test S), delay 0.55 s (11.12). Per run the true lag
is drawn from 0.4-0.9 s, the speed curve from 70-130 % of the table and the head height from 1.2-1.8 m; the
controller does not know them. 20 runs per row. **Simulation = estimated, not flown.** The 17.12 damping and
feed-forward options (--ovh-kd, --ovh-ff) are not in git, so the OLD rows are the rule without them.

## Gabi's single steps (0.4 m: 3 away, 3 right, 3 left; 9 steps x 20 runs = 180 steps)

| controller | settled (< 0.25 m, held 1 s) | median settle s | steps with overshoot > 15 % | worst overshoot | user out of picture |
|---|---|---|---|---|---|
| OLD stand/steps 17.12 (k 0.5, min 0.18, max 0.25) | 173/180 | 1.7 | 166/180 | 135 % | 0.0 % |
| OLD walk 4P 17.12 (k 1.0, min 0.18, max 0.35) | 107/180 | 1.6 | 167/180 | 298 % | 4.8 % |
| NEW steps (v_max 0.5) | 180/180 | 2.5 | 2/180 | 27 % | 0.0 % |
| NEW walk (v_max 0.6, matches the walker) | 180/180 | 1.3 | 162/180 | 95 % | 0.0 % |
| NEW walk (v_max 1.2, matches the walker) | 180/180 | 1.3 | 179/180 | 125 % | 0.0 % |

## Walk slow (0.6 m/s for 6 m, then stands; 20 runs)

| controller | user in picture | user within 0.5 m | overshoot after he stops (m, median / worst) | top drone speed (median, m/s) |
|---|---|---|---|---|
| OLD stand/steps 17.12 (k 0.5, min 0.18, max 0.25) | 98 % | 64 % | 0.34 / 0.55 | 0.89 |
| OLD walk 4P 17.12 (k 1.0, min 0.18, max 0.35) | 97 % | 68 % | 0.43 / 1.21 | 1.34 |
| NEW steps (v_max 0.5) | 83 % | 29 % | 0.00 / 0.13 | 0.73 |
| NEW walk (v_max 0.6, matches the walker) | 98 % | 79 % | 0.47 / 0.59 | 0.87 |
| NEW walk (v_max 1.2, matches the walker) | 100 % | 88 % | 0.51 / 0.88 | 1.02 |

## Walk normal (1.0 m/s for 6 m, then stands; 20 runs)

| controller | user in picture | user within 0.5 m | overshoot after he stops (m, median / worst) | top drone speed (median, m/s) |
|---|---|---|---|---|
| OLD stand/steps 17.12 (k 0.5, min 0.18, max 0.25) | 25 % | 16 % | 0.00 / 0.00 | 0.82 |
| OLD walk 4P 17.12 (k 1.0, min 0.18, max 0.35) | 85 % | 48 % | 0.74 / 1.27 | 1.60 |
| NEW steps (v_max 0.5) | 22 % | 16 % | 0.00 / 0.00 | 0.62 |
| NEW walk (v_max 0.6, matches the walker) | 33 % | 18 % | 0.00 / 0.04 | 0.91 |
| NEW walk (v_max 1.2, matches the walker) | 96 % | 70 % | 0.93 / 1.01 | 1.62 |

Lost = the user left the picture; the simulated drone then hovers (as the real code does, apart from the come-back prompt).
Script: `1_CODE/speed_ctrl_sim.py`, controller: `1_CODE/speed_ctrl.py`.
