# Next field day - MUST-DO additions (7.12, Dareen + Claude). Read together with `M06_field_day_manual.md`.

## R1. Real-flight tracker test (not only the twin)
Why: BoT-SORT was chosen on recorded clips and in the twin. A tracker choice must also be checked on REAL flight footage.
1. In DJI Fly start recording on the drone's built-in storage at take-off (clean footage, no overlays); our `_follow.mp4` has boxes drawn on it, so it cannot be re-run.
2. Fly the normal AUTO_TESTS + the crossing scenes (3 people). Keep the `_follow.csv` as always.
3. Back at the laptop: copy the drone clip, run the six trackers on it (`m06_track.py`, same grid as 24.11), then
   `python m06_loss_recovery.py <folder>` -> losses / recovery / longest unbroken per tracker on REAL footage.
4. Write the result in `M06_field_day_<date>.md` next to the twin prediction (twin vs real = validation of the twin).
Open code idea (after a dry-run test, never untested before a flight): `--save-raw` in `m06_follow.py` to write the clean frames too.

## R2. Out-of-frame behaviour (the drone does not search far)
Now: UNSURE (< 2 s lost) = slow turn toward the side she left (SEARCH_YAW 0.15), LOST (>= 2 s) = hover. No forward/back search.
Test: walk out of frame left/right, count seconds until re-found; note it in the field note. Improvement for semester B (decide with Gabi): longer slow scan, then hold.

## R3. Real HOTA / IDF1 inputs
Film the crossing scenes (3 people, clear ID swaps), 1-2 min each, so they can be labelled in CVAT with one track ID per person.

## R4. Live YOLO11m on battery
Log live FPS (battery, cabled phone). If < 15 -> YOLO11n. Write the number down.
