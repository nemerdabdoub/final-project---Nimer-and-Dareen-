---
description: Pre-flight check before taking off (read only; never moves the drone)
---
Run from the repo root: `python 1_CODE/preflight.py`

Show the result to the user as a short list with ✅ (OK), ❌ (FAIL) and ⚠️ (WARN), then the "by hand" items as tick boxes.

- If it ends with READY: tell the user it is ready, and that THEY start the flight: `cd 1_CODE` then `python run_with_adb.py record_video.py`
  (or the script they planned), press **T** to take off; with no stick input the drone hovers; **L** = land; emergency = thumb on the
  phone or double-click `FORCE_LAND.bat`. Do NOT start a take-off yourself.
- If it ends with NOT READY: list only what failed and how to fix each item, and say clearly: do not fly yet.

**ALWAYS, at the end (every time this command runs):** also show the field-day must-do list from `2_MILESTONES/M06_next_field_day_ADDITIONS.md` (R1-R5)
as tick boxes, tell the user which ones are NOT done yet in the latest field note, and remind: the clean video `<name>_raw.mp4` is saved automatically
next to the annotated one (check it exists after each test); live FPS (battery) and CPU FPS must be written down for the YOLO11n/11m decision.
