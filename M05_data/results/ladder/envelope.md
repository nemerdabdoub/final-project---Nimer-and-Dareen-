# Operating envelope - fastest user the drone keeps in view

Turn curve: ESTIMATED (m06_follow.STICK_CURVE, 10.12 numbers; fly the stick ladder to measure). Stick 0.20 -> 22.0 deg/s. Zone line 0.30 -> margin 28.7 deg to the edge. Delay 0.46 s. HFOV 82 deg (ESTIMATED).

| distance m | turn limit m/s | delay limit m/s | max speed ACROSS m/s | slow walk | normal walk | fast walk |
|---|---|---|---|---|---|---|
| 2 | 0.77 | 2.18 | **0.77** | too fast | too fast | too fast |
| 3 | 1.15 | 3.27 | **1.15** | OK | too fast | too fast |
| 4 | 1.54 | 4.36 | **1.54** | OK | OK | too fast |
| 5 | 1.92 | 5.44 | **1.92** | OK | OK | too fast |
| 7 | 2.69 | 7.62 | **2.69** | OK | OK | OK |
| 10 | 3.84 | 10.89 | **3.84** | OK | OK | OK |

Minimum distance to follow someone walking ACROSS (turn limit): slow walk 0.8 m/s -> 2.1 m, normal walk 1.4 m/s -> 3.6 m, fast walk 2.0 m/s -> 5.2 m

Walking straight AWAY: forward speed NOT measured yet -> fly the forward ladder (FIELD_TODAY 16), then rerun.

Limits of this model: user exactly side-on (worst case), straight walk, steady turn rate (no speed-up time), no help from --predict. Check: flight 14 (zone) - note where she left the picture vs her speed.
