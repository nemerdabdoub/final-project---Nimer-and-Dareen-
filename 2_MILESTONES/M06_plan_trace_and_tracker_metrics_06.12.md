# M06 (due 7.12): requirement trace against the signed work plan + losses/recovery + user-identity F1 (6.12, Dareen)

Source of the requirements: the signed work plan (`work_plan_3760_revised`, approved by the supervisor): milestone "Tracking the user", test line
"by 7.12: continuous tracking for 60 s, the number of tracking losses measured and documented; a results table comparing the
tracking methods, tracking losses and recovery time; a demo video". Note 3 of the plan: the numbers in the test lines are suggested
goals; if one is not met we present the actual result and decide with the supervisor how to continue.

## 1. Trace: plan line -> what we have -> status
| plan line (M06) | evidence | status |
|---|---|---|
| Tracking with Kalman filter + distance controller (OpenCV + YOLO) | `m06_follow.py` (BoT-SORT Kalman motion model + P controller, FOLLOWING / UNSURE / LOST); closed loop flown 25.11: all turns in the right direction, distance stops at the target | done, flown |
| Continuous tracking 60 s | recorded 60 s clip `161951_..._test60`: user known 83.6 %, longest unbroken stretch 9.9 s (BoT-SORT); one 60 s FOLLOW flown 25.11 (33-55 % followed before the clothes fix) | partly: 60 s covered, but not "unbroken" |
| Number of tracking losses + recovery time | **new 6.12**, `M05_data/results/m06_loss_recovery_06.12/` (below) | done offline; flight logs to add |
| Compare tracking methods (BoT-SORT, ByteTrack, OC-SORT, StrongSORT) | 6 Ultralytics trackers on 2 clips (24.11) and on hand labels in the twin (26.11); StrongSORT is not in Ultralytics (its adaptive Kalman idea is) | done, StrongSORT stated |
| HOTA / IDF1 (TrackEval) | needs multi-person identities; our hand labels only have `user` / `person` classes (no person IDs) -> **single-identity user F1 below instead**; TrackEval needs a CVAT crossing label set | open (honest) |
| Demo video | closed-loop and automatic-run videos from 25.11 on the flight laptop | to pick |
| Req. 1 user identified >= 90 % (lab) | detected 99 %, identified 73 % (turban only) -> M06 tracking + clothes: twin 82.6 % | not yet (reported with the cause) |
| Req. 3 >= 10 FPS | 18-21 FPS live on battery (YOLO11m) | met |

## 2. Tracking losses and recovery time (`1_CODE/m06_loss_recovery.py`, 6.12)
Definitions: *known* = a user box is held (does not prove it is the right person); *first find* = acquisition, not a loss;
*loss* = a gap after the first find; *recovery* = length of the gap; *LOST >= 2 s* = the hover state of `m06_follow.py`.
Recorded 60 s walk (751 frames, 12.5 samples/s), YOLO11n + turban colour + tracker, run on 24.11:

| tracker | known % | losses | recovery mean / median / max (s) | LOST >= 2 s | longest unbroken (s) |
|---|---|---|---|---|---|
| **BoT-SORT** | 83.6 | 9 | 0.73 / 0.08 / 5.04 | 1 | 9.9 |
| OC-SORT | 82.7 | 10 | 0.66 / 0.12 / 5.12 | 1 | 14.5 |
| Deep OC-SORT | 82.8 | 10 | 0.65 / 0.08 / 5.12 | 1 | 14.5 |
| TrackTrack | 82.7 | 11 | 0.65 / 0.08 / 5.12 | 1 | 9.9 |
| ByteTrack | 82.2 | 12 | 0.57 / 0.08 / 5.36 | 1 | 14.5 |
| FastTrack | 82.3 | 12 | 0.57 / 0.08 / 5.36 | 1 | 14.5 |

Reading: most losses are one-sample dropouts (median 0.08 s = one sample); **one real 5 s loss** is the same in every tracker
(cause not yet checked by eye in the video - to do). The 30 s clip (`161825`) has no loss after the first find (user first seen at 11.6 s) and cannot
separate the trackers. Weakness: one 60 s clip, one actor, detector YOLO11n (flights use YOLO11m) - to repeat on the flight logs:
`python m06_loss_recovery.py ..\3_EVIDENCE\m06_tracking\*_follow.csv`.

## 3. User-identity F1 (single-identity analogue of IDF1), twin vs hand labels (26.11 data)
F1 = 2*TP / (2*TP + FP + FN) with TP = locked box on the user (IoU >= 0.3), FP = wrong person or false pick, FN = missed or wrong.
Our labels hold ONE identity (the user), so this is not TrackEval's multi-object HOTA/IDF1; it is the same idea restricted to the user.
Session 1 (41 user frames): BoT-SORT 86.5 %, OC-SORT / Deep OC-SORT 85.3 %, ByteTrack / FastTrack 83.8 %, TrackTrack 83.3 %.
Hold-out session 2 (7 user frames, YOLO11m): 92.3 % (YOLO11n 83.3 %). The differences between trackers are 1-2 frames = noise;
BoT-SORT stays the choice because it has the fewest wrong frames and compensates the drone's own turning.

## 4. Open before / after 7.12 (honest list)
1. Flight logs -> losses / recovery in flight (run the script on the `_follow.csv` of the 25.11 auto run).
2. Crossing clips with 3 people + CVAT labels -> real ID swaps, TrackEval HOTA / IDF1, ReID on/off (plan line, needs a field day).
3. Demo video choice; delay test x10 (loop delay now 2 samples ~0.5 s).
