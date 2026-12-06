# Tracking milestone (due 7.12.26) — one-page summary, DRAFT (updated 6.12)

**Question (approved work plan):** keep THE user identified and followed — user detection (colour marker vs YOLO), tracking
with a Kalman-based tracker, a distance controller, tracker comparison on labelled clips, YOLOE check for strollers/scooters.

## What works (measured)
| item | result | evidence |
|---|---|---|
| User detection (hybrid YOLO + turban) | 403 hand-labelled frames: 89.8 % frames correct (head area 20 %), 0 false alarms | `M05_data/results/head_area_25.11/` |
| Model choice | YOLO11m better than 11n (paired test p = 0.016); live on battery ~18–21 FPS | `paired_test_25.11/`, `speed_charger_vs_battery_25.11/` |
| User score per box (identity, not detection) | AUC 0.914 (turban), 0.978 (turban + clothes) | `user_score_25.11/`, `body_cues_25.11/` |
| Tracker | BoT-SORT (Kalman motion model) best of 6; guarded ID switch stops the red-shirt takeover (switches 10 → 3) | `M06_tracker_grid_23.11.md`, `head_area_25.11/summary.md` |
| Safety states | FOLLOWING / UNSURE (search turn) / LOST (hover); battery stop 30 %; people-close hold; FORCE LAND | `m06_follow.py`, `session.py` |
| **Closed loop in flight** | yaw: all turns in the right direction (282/282, 872/872); distance: stops at the target size; one fully automatic run (self take-off → turn/follow/side → self landing) | `M06_field_day_25.11.md` |
| Loop delay | ≈ 0.5 s total (command ≈ 256 ms) — 2 samples | field day note |
| Digital twin | model from field measurements; validated (50 vs 55 % followed); recognition is the bottleneck; clothes learning 50 → 82.6 % | `twin_25.11/twin_results.md` |
| Twin on the crossing clip (session 1, red shirt) | followed 62.7 % → 64.7 % with clothes learning (people in view only 68 %) — small gain; the twin cannot yet say WHO was followed (needs labels) | `twin_25.11/` |
| Twin vs hand labels (26.11) | right when in view: 11n 71 %, **11m 78 %**, 26m 80 %; hold-out 6/7 (11m); 0 false picks / 239; 6 trackers tied 73–78 %, BoT-SORT fewest wrong | `M06_twin_accuracy_and_trackers_26.11.md` |
| YOLOE / YOLO-World | not usable as is for strollers/scooters (boxed bikes as "stroller") → train later | `M05_newclips_bikes_openvocab_22.11.md` |
| **Losses + recovery time (plan line)** | recorded 60 s walk, BoT-SORT: user known 83.6 %, 9 losses, recovery median 0.08 s / mean 0.73 s / max 5.04 s, 1 loss ≥ 2 s (5 s = user walked out of the picture, a woman stayed in view and was correctly NOT picked); 6 trackers within 1–3 losses | `m06_loss_recovery_06.12/`, `1_CODE/m06_loss_recovery.py` |
| **Losses + recovery IN FLIGHT (25.11 logs)** | short losses recover in 0.2–0.5 s; auto-run FOLLOW: user known 58 %, one 23 s loss (user centred in view but NOT recognised: turban 0.00 under indoor lamps after an ID change -> recognition, not turning); longest unbroken 25 s (yaw run 3: 95 % known, 24 s) → 60 s in flight **not met yet** (YOLO11n, yaw 0.2, no clothes) | `m06_loss_recovery_06.12/flight_table.md` |
| User-identity F1 (single-identity analogue of IDF1) | session 1: BoT-SORT 86.5 %, others 83–85 %; hold-out 92.3 % (YOLO11m); differences = 1–2 frames | `M06_plan_trace_and_tracker_metrics_06.12.md` §3 |

## Pass lines vs the approved work plan (note 3 of the plan: targets are suggestions; a missed target is reported and agreed with the supervisor)
| plan line / pass line | status |
|---|---|
| Plan: continuous tracking 60 s, losses + recovery time documented | **documented**: offline 60 s clip + flight logs; 60 s unbroken in flight **not yet** (best 25 s) |
| Plan: tracking-methods comparison table | **done** (6 trackers, 2 clips + hand-label twin); StrongSORT not in Ultralytics (stated) |
| Plan: HOTA / IDF1 | **open**: labels have one identity (user), no person IDs → user-identity F1 given instead; TrackEval needs CVAT crossing labels |
| Plan req. 1: user identified ≥ 90 % (lab) | detected 99 %, identified 73 % (turban) → twin 82.6 % with clothes learning (flight 33–55 % before the fix) → **not yet** |
| Plan req. 3: ≥ 10 FPS | 18–21 FPS live on battery → **yes** |
| Our own stricter line: ≤ 1 ID swap in 10 crossings | needs labelled crossing clips → **open** |
| Our own stricter line: 0 wrong-person follows | session 1: red shirt never USER with the guarded switch → **so far yes** (1 clip) |

## Still to do (Nimer abroad from 12.12)
1. [x] 6.12: `m06_loss_recovery.py` on the 25.11 flight logs → `flight_table.md` (best unbroken 25 s; one 23 s loss).
2. Fly AUTO_TESTS (YOLO11m + clothes learning) → confirm the 82 % in flight; delay test ×10 + turn-speed test → calibrate the twin.
3. Crossing clips (3 people) → CVAT labels → ID swaps, TrackEval HOTA / IDF1, ReID on/off.
4. Demo video + questions for Gabi (next plan milestone: target detection + RRT* in simulation by 21.12, integration by 11.1).
