# Handoff 7.12 (cloud session -> Dareen's local Claude Code). Read after `git pull`.

## Changed in git today (all small, pushed)
- `1_CODE/m06_follow.py`: (a) saves a CLEAN video `<name>_raw.mp4` next to the annotated `_follow.mp4` (`--no-raw` = off; tested offline on a recorded clip, live path not yet tested -> check the file exists after the first live test); (b) NEW option `--edge-extra X` (default 0 = unchanged behaviour): raises the yaw cap near the image edge to catch a fast walker. NOT used in flights until the twin test below is read.
- `1_CODE/twin.py`: `--edge-extra`, `--sweep-edge` (baseline / predict / edge 0.15 / edge 0.25 / edge 0.25 + predict). RESULT (cloud, 20.11 clip, YOLO11n): NO gain - baseline 81.2 %, edge-extra 79.5-79.7 %, predict 81.7 % (noise); `M05_data/results/twin_edge_07.12/summary.md`. Edge stays OFF. Re-run `--sweep-edge` on the 25.11 walk clips on the laptop (fast walks to the edge) before any flight use.
- `1_CODE/m06_loss_recovery.py`, `1_CODE/contrib_log.py`; `2_MILESTONES/COMMITMENTS_12.12-3.1.md`, `M06_next_field_day_ADDITIONS.md` (R1-R6), `4_DOCUMENTS/CONTRIBUTION_STATEMENT_DRAFT.md`, `MEETING_MINUTES_TEMPLATE.md`; `.claude/commands/start_ready.md` now ends with the R1-R6 reminder.

## Standing instructions from Dareen (follow them)
1. **When she says "field day" / "we're flying": run `M06_next_field_day_ADDITIONS.md` R1-R6 ACTIVELY** - ask which are done, remind step by step, and at the end ask for the numbers and fill the field note. Do not wait for a date; the date is not known.
2. **Final YOLO choice (11n vs 11m) must rest on real data (R4):** live FPS on battery, CPU-only FPS on the flight laptop (`set CUDA_VISIBLE_DEVICES=` first), accuracy on real flight footage. Fill one table, then state the choice (rule: 11m if >= 15 FPS live on battery). Do this automatically on the field day.
3. **Edge catching (R5):** it is standard in follow-me drones (P/PID on the box error + feed-forward / delay prediction + gain that grows with error). Cloud result says no gain on one clip, so it is NOT applied; apply for the next flight ONLY if the twin shows a clear gain without more oscillation; then fly it with `--edge-extra` and `--predict`, numbers in the field note.
4. **Real-flight tracker test (R1) and HOTA/IDF1 (R3, R6, TrackEval)** stay on the list until done.
5. **Friday 11.12 weekend session:** "explain every block" (what it does, why, measured result) + fill the `can explain it` column of the statement draft.
6. Keep all project documents neutral (no personal information about either partner); keep the private evidence log on her laptop only, never in git.
