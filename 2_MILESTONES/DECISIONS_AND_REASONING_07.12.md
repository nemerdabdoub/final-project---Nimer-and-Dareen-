# Dareen's questions, considerations and the reasoning behind each answer (7.12.26, from the cloud session)
Read this at the start of a session after `git pull`. It is the THINKING, not just the instructions: what Dareen asked, why she asked it,
what we found when we checked the repo, what was decided, and what is still open. Neutral project text only.

## 0. How Dareen wants Claude to work (learned today)
- **Check before answering.** Several earlier answers were stated more strongly than the repo supported (FPS "measured" when part was estimated; "no comparison table" when one existed).
  Rule: look it up in the repo first; separate MEASURED / ESTIMATED / NOT DONE out loud; never quote a number you did not find.
- **Simple words first**, then the detail. Explain what a method is (tracker, HOTA, twin) before using its name.
- **Automate and remind**: she will not remember the field-day items. When she says "field day / we're flying", run `M06_next_field_day_ADDITIONS.md` R1-R6 actively; do not wait for a date.
- **Do things, do not just suggest them**, but flight-critical changes go in OFF by default and are applied only after an offline/twin test (she accepted this).
- Keep project files neutral; her private evidence log stays on her laptop only.

## 1. What to explain to Gabi: aim -> what we did -> what we got -> what is open
- Aim: autonomous DJI Neo finds one user, follows, guides to a target. M06 plan line: 60 s tracking, losses + recovery time, tracker comparison, demo.
- Did: hybrid detection (YOLO + turban colour + clothes colour), 6 trackers compared, BoT-SORT + sticky/guarded ID, FOLLOWING/UNSURE/LOST states, yaw/forward controller, digital twin.
- Got: offline 60 s walk, BoT-SORT: user known 83.6 %, 9 losses, recovery median 0.08 s, one ~5 s gap (user out of view, stranger correctly not picked).
  Real flights (25.11 logs): best unbroken ~25 s, one 23 s loss = user IN view but not recognised (turban orange-red under lamps) -> flight turban range fix, twin indoor 44 -> 73 %, NOT yet flown.
- Open (say it first): no flight this week; user identified >= 90 % not met in flight; HOTA/IDF1 not done.

## 2. Her questions and what we found
**FPS - "did we calculate it on the field day, GPU or CPU?"** Measured 25.11 (whole pipeline, GPU RTX 5050, OFFLINE clip): 11n 31.7 charger / 23.1 battery; 11m 28.8 / 20.7.
Live (phone cabled) measured only with 11n on charger: 27.8 vs 31.7 offline = -12 %. Flown runs ~19-20 FPS. YOLO11m LIVE on battery = estimated ~18, NOT yet measured. CPU-only: 11m 6.5 FPS (23.11, below the 10 FPS requirement); 11n CPU not re-measured.
-> R4: measure live battery FPS + CPU FPS for 11n and 11m on the field day, plus accuracy on real flight footage, then state the final choice (rule: 11m if >= 15 FPS live on battery; 11m is more accurate, paired test p = 0.016, twin 78 % vs 71 %).

**"Why should I trust the twin?"** The twin replays a recorded clip as the camera with a virtual drone (measured delay ~0.5 s, turn rate, lag). Validated against ONE real run: 50 % vs 55 % followed. Good for RANKING fixes (indoor fix 44 -> 73 %), not for exact flight numbers. A real-flight check closes it (R1).

**"Why BoT-SORT? Where is the comparison table?"** The table exists (`M06_twin_accuracy_and_trackers_26.11.md` s.2, `M06_tracker_grid_23.11.md`, `M05_data/results/m06_loss_recovery_06.12/`). 6 trackers nearly tied (73-78 % in the twin). BoT-SORT chosen: fewest wrong-person frames, best on 23.11 (84 % user kept, 8 corrections vs 15 ByteTrack), and the only one that compensates the drone's own turning. Differences are within noise -> say so; real-flight footage settles it (R1).
Plain words: every tracker predicts where each person will be (Kalman guess) and matches the guess to new boxes to keep the ID; ByteTrack also uses weak boxes; BoT-SORT adds camera-motion compensation (+ optional appearance); OC-SORT re-fixes the guess after occlusion; StrongSORT is not in Ultralytics.

**"Did we try shape/outlines?"** Yes (Nimer's idea, `M06_nimer_ideas_body_cues_motion_yaw_25.11.md`): turban AUC 0.928; clothes colour 0.846; body outline (HOG-style) 0.759; turban+clothes 0.978; +outline 0.976 -> outline adds nothing (people look alike from a drone, outline changes every step). Pixel motion rejected as identity cue (two walkers move alike).

**"Shouldn't it have followed him? When he leaves the frame the drone should turn and re-catch him."** The 60 s clip is a recording - nothing moves. In flights: UNSURE (< 2 s lost) = slow turn toward the side he left (SEARCH_YAW 0.15); LOST (>= 2 s) = hover; no forward/back search (deliberate, safety). The 23 s loss was not out-of-view but not-recognised. Why he escapes: yaw cap 0.25, loop delay ~0.5 s.
Edge catching is standard in follow-me drones (P/PID on box error + feed-forward / delay prediction + gain growing with error). Implemented as `--edge-extra` (default 0 = off) + `twin.py --sweep-edge`. Twin result (20.11 clip): NO gain (81.2 % baseline vs 79.5-79.7 % edge, predict 81.7 % = noise), because he was in view 94 % and rarely outran the turn. Decision: OFF; re-run on the 25.11 walk clips (fast walks) on the laptop; fly only if clearly better (R5).

**"Do we need two videos (clean + boxes)?"** Yes: tracker re-runs and CVAT labelling need clean frames. Done: `m06_follow.py` saves `<name>_raw.mp4` automatically (`--no-raw` off); tested offline, live path untested -> check the file exists after the first live test. DJI Fly recording on the drone is optional (not recommended as primary: timing offset to the CSV, extra tap risk in flight, storage); coded control of the record button was not done.

**"What are HOTA / IDF1? Did we run TrackEval?"** No. They score ID-keeping per real person and need ground truth with a track ID per person; our labels only have user/person. Stand-in: user-only F1 (BoT-SORT 86.5 %, session 1). Needs crossing clips (R3) labelled in CVAT -> TrackEval (R6). Remind on every field day until done.

## 3. Accountability / records (neutral)
- Commitments table `COMMITMENTS_12.12-3.1.md` (owners, dates; fill after the 7.12 meeting), `contrib_log.py` (own commits, facts only), `CONTRIBUTION_STATEMENT_DRAFT.md` (per-block facts + caveats; joint items stay joint, e.g. YOLO11m decision work, simulator, task lists were done together).
- Dareen decided NOT to send meeting minutes and cannot ask Gabi about individual assessment now; instead: check the course guidelines on Moodle later; explain-every-block session Friday 11.12 (scheduled).
- Both of us must be able to explain every block (examiner), AI use per block in `5_LOGS/Project_logs.xlsx` (laptop only).

## 4. Open list (owner: Dareen unless noted)
Field day before 12.12 if possible: AUTO_TESTS with indoor turban fix + clothes learning (FOLLOW >= 80 %, 0 wrong person), crossing clips, delay x10, out-of-frame test, R1-R6; confirm the plan's pass lines with Gabi; fill the commitments table after the meeting.
