# Next field day - MUST-DO additions (7.12, Dareen + Claude). Read together with `M06_field_day_manual.md`.


**7.12 after the Gabi meeting - priority on the field day:** Gabi's ladder first (steady hover, single steps, from above, side camera; `FLIGHT_DAY.bat` steps 3-5 are MUST). R1/R4/R7 come for free from those flights. R3/R6 postponed, R5 off.
## R1. Real-flight tracker test (not only the twin)
Why: BoT-SORT was chosen on recorded clips and in the twin. A tracker choice must also be checked on REAL flight footage.
1. **Automatic since 7.12:** `m06_follow.py` now saves a CLEAN video `<name>_raw.mp4` (no boxes/text, same frames the tracker saw) next to the annotated `<name>_follow.mp4`
   (`--no-raw` switches it off). Tested offline on a recorded clip; the live path uses the same writer code, check the file exists after the first live test.
   Optional extra (better quality, not needed for the tracker test): tap the record button in DJI Fly (in the mirrored window) before take-off and stop after landing; the clip stays on the drone/phone - check where in the app.
2. Fly the normal AUTO_TESTS + the crossing scenes (3 people). Keep the `_follow.csv` as always.
3. Back at the laptop: copy the drone clip, run the six trackers on it (`m06_track.py`, same grid as 24.11), then
   `python m06_loss_recovery.py <folder>` -> losses / recovery / longest unbroken per tracker on REAL footage.
4. Write the result in `M06_field_day_<date>.md` next to the twin prediction (twin vs real = validation of the twin).

## R2. Out-of-frame behaviour (the drone does not search far)
Now: UNSURE (< 2 s lost) = slow turn toward the side she left (SEARCH_YAW 0.15), LOST (>= 2 s) = hover. No forward/back search.
Test: walk out of frame left/right, count seconds until re-found; note it in the field note.
**7.12:** `--search-lost` coded (slow turn on the spot, max one full turn, then hover; off by default). If the twin search test shows no harm: fly the out-of-frame test twice, without and with `--search-lost`, same walker, and compare the re-find time. Improvement for semester B (decide with Gabi): longer slow scan, then hold.

## R3. Real HOTA / IDF1 inputs - POSTPONED (7.12: Gabi asked for the ladder first; crossings only if time is left)
Film the crossing scenes (3 people, clear ID swaps), 1-2 min each, so they can be labelled in CVAT with one track ID per person.

## R4. Final YOLO choice backed by real data (11n vs 11m)
Write all of these in the field note (one small table), then state the final choice:
- live FPS on battery, cabled phone: 11m and 11n (rule: 11m if >= 15 FPS);
- CPU-only FPS on the flight laptop: 11m and 11n (`m06_follow.py --video CLIP --seconds 60` with the GPU hidden: `set CUDA_VISIBLE_DEVICES=` first) - 11m was 6.5 FPS on CPU on 23.11, 11n not re-measured;
- accuracy on real flight footage (follow % and wrong-person frames) if both models were flown.
Claude: ask for these numbers at the end of the field day and fill the table.

## R5. Catching him at the edge - stays OFF (twin 7.12: no effect)
Now: yaw P-controller keeps him centred, max stick 0.25, loop delay ~0.5 s -> a fast walker leaves the picture before the drone catches up.
Idea: stronger turn near the image edge + predict where he will be (`--predict` Smith predictor already exists, not flown yet; needs the measured yaw rate, test B3b).
Steps: twin run with/without edge boost -> only if better, field test with `--predict` and a higher max yaw (0.3-0.4) -> numbers in the field note.
**Claude does this AUTOMATICALLY when Dareen says "flight day" (asked 7.12):**
1. Morning, before leaving (laptop, GPU env, ~10 min per clip, run in the background): `python twin.py --video <25.11 walk clip> --seconds 0 --colour --model yolo11m.pt --sweep-edge`
   on the 25.11 walking clips (`3_EVIDENCE/m06_tracking/live_20261125_162446_follow.mp4`, `live_20261125_163306_follow.mp4`, `3_EVIDENCE/2026-11-25/164955_recording_walk_60s.mp4`).
   Pass to fly it: FOLLOWING clearly higher (>= +5 points on at least 2 clips) AND direction changes per minute not higher. Cloud result 7.12 (20.11 clip): no gain.
2. If it passes: one extra short FOLLOW run with `--edge-extra <best> --predict` right after the normal one (same place, same walker), and compare the two in the field note.
   If it does not pass: do not fly it; write "edge: no gain on N clips" in the field note.
3. After the flight: run the same sweep on the new `_raw.mp4` clips (fast walks) so the decision rests on the newest footage.

## R7. Frozen-picture stop, live check (2 min, BEFORE take-off)
Drone ON THE GROUND, props not spinning, AUTO_TESTS running: pull the phone USB cable for 3 s, plug back.
Pass: the laptop shows VIDEO FROZEN and says "Video frozen. Hovering." within ~1 s. Note it in the field note. (`2_MILESTONES/M06_safety_and_control_quality_07.12.md`)
After the flight: `python m06_control_quality.py <new logs>` -> centred %, off-centre, direction changes vs the 25.11 baseline.

## R6. TrackEval (HOTA / IDF1) - POSTPONED (needs R3)
Not done yet. After the crossing clips are filmed: label with CVAT (one ID per person), then run TrackEval. Remind the user on every field day until done.
