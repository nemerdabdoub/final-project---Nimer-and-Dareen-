# Old overhead rule vs new speed controller (simulation, 21.12, Nimer)

Model from measured numbers: stick -> speed (Dareen 16.12, test S), delay 0.55 s (11.12). Per run the true lag
is drawn from 0.4-0.9 s, the speed curve from 70-130 % of the table and the height above the head from 1.0-2.5 m (flown: drone ~2.1-4 m); the
controller does not know them (rows '+ H' get the on-screen height every 2 s, one decimal, and assume a 1.65 m head while the true head is 1.55-1.75 m; rows '+ speed' also get the on-screen horizontal speed ~3 times/s, 0.2 s old, one decimal - ESTIMATED read rate and screen delay). 20 runs per row. **Simulation = estimated, not flown.** The 17.12 damping and
feed-forward options (--ovh-kd, --ovh-ff) are not in git, so the OLD rows are the rule without them.

## Gabi's single steps (0.4 m: 3 away, 3 right, 3 left; 9 steps x 20 runs = 180 steps)

| controller | settled (< 0.25 m, held 1 s) | median settle s | steps with overshoot > 15 % | worst overshoot | user out of picture |
|---|---|---|---|---|---|
| OLD stand/steps 17.12 (k 0.5, min 0.18, max 0.25) | 167/180 | 1.8 | 120/180 | 140 % | 0.0 % |
| OLD walk 4P 17.12 (k 1.0, min 0.18, max 0.35) | 139/180 | 1.7 | 129/180 | 243 % | 6.8 % |
| NEW steps (v_max 0.5) | 165/180 | 2.9 | 4/180 | 30 % | 0.0 % |
| NEW steps + H from the screen | 180/180 | 2.4 | 1/180 | 17 % | 0.0 % |
| NEW steps + H + speed from the screen | 180/180 | 2.3 | 1/180 | 21 % | 0.0 % |
| NEW walk (v_max 0.6, matches the walker) | 180/180 | 1.3 | 109/180 | 80 % | 0.0 % |
| NEW walk 0.6 + H from the screen | 180/180 | 1.2 | 163/180 | 82 % | 0.0 % |
| NEW walk 0.6 + H + speed from the screen | 180/180 | 1.3 | 142/180 | 80 % | 0.0 % |
| NEW walk (v_max 1.2, matches the walker) | 180/180 | 1.3 | 131/180 | 130 % | 0.0 % |

## Walk slow (0.6 m/s for 6 m, then stands; 20 runs)

| controller | user in picture | user within 0.5 m | overshoot after he stops (m, median / worst) | top drone speed (median, m/s) |
|---|---|---|---|---|
| OLD stand/steps 17.12 (k 0.5, min 0.18, max 0.25) | 100 % | 56 % | 0.33 / 0.59 | 0.86 |
| OLD walk 4P 17.12 (k 1.0, min 0.18, max 0.35) | 94 % | 64 % | 0.22 / 0.85 | 1.25 |
| NEW steps (v_max 0.5) | 89 % | 27 % | 0.00 / 0.22 | 0.72 |
| NEW steps + H from the screen | 86 % | 30 % | 0.00 / 0.00 | 0.73 |
| NEW steps + H + speed from the screen | 82 % | 28 % | 0.00 / 0.00 | 0.73 |
| NEW walk (v_max 0.6, matches the walker) | 100 % | 76 % | 0.46 / 0.58 | 0.87 |
| NEW walk 0.6 + H from the screen | 100 % | 80 % | 0.44 / 0.57 | 0.88 |
| NEW walk 0.6 + H + speed from the screen | 100 % | 77 % | 0.53 / 0.69 | 0.86 |
| NEW walk (v_max 1.2, matches the walker) | 100 % | 84 % | 0.54 / 1.06 | 0.98 |

## Walk normal (1.0 m/s for 6 m, then stands; 20 runs)

| controller | user in picture | user within 0.5 m | overshoot after he stops (m, median / worst) | top drone speed (median, m/s) |
|---|---|---|---|---|
| OLD stand/steps 17.12 (k 0.5, min 0.18, max 0.25) | 36 % | 20 % | 0.00 / 0.49 | 0.89 |
| OLD walk 4P 17.12 (k 1.0, min 0.18, max 0.35) | 92 % | 58 % | 0.56 / 1.29 | 1.58 |
| NEW steps (v_max 0.5) | 26 % | 16 % | 0.00 / 0.00 | 0.72 |
| NEW steps + H from the screen | 27 % | 16 % | 0.00 / 0.00 | 0.69 |
| NEW steps + H + speed from the screen | 27 % | 16 % | 0.00 / 0.00 | 0.69 |
| NEW walk (v_max 0.6, matches the walker) | 50 % | 25 % | 0.00 / 0.06 | 0.94 |
| NEW walk 0.6 + H from the screen | 51 % | 27 % | 0.00 / 0.06 | 0.94 |
| NEW walk 0.6 + H + speed from the screen | 51 % | 27 % | 0.00 / 0.02 | 0.94 |
| NEW walk (v_max 1.2, matches the walker) | 100 % | 65 % | 0.98 / 1.23 | 1.53 |

Lost = the user left the picture; the simulated drone then hovers (as the real code does, apart from the come-back prompt).
Script: `1_CODE/speed_ctrl_sim.py`, controller: `1_CODE/speed_ctrl.py`.
