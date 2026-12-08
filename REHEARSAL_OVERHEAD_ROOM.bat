@echo off
rem OVERHEAD IN THE ROOM (8.12): the drone hovers DIRECTLY ABOVE you, camera straight down (-90), holds still 1 min.
rem 1) Drone on the blanket, your chair 1 m NEXT to it (not under it). Sit. Phone in hand, laptop beside you, voice on.
rem 2) It takes off + climbs a little by itself, then ASKS: SPACE = higher, D = lower, K = this height is OK (no timer - it waits for K). Target: drone level with the 190 sticker. Max 10 s climbing.
rem 3) Camera tilts straight down (~10 s): SLIDE your chair under the drone and sit still (head ~1.2 m, ~80 cm below it).
rem 4) 1 minute: the drone sends NO steering, it only holds its own position (= Gabi's "it stands above, stands").
rem 5) "LANDING IN 10 s": slide out from under it, then it lands by itself. Esc = hover, FORCE_LAND.bat.
rem NEVER stand up under the drone (only ~20 cm above your head). Battery > 40 %%.
cd /d "%~dp01_CODE"
set DRONE_SIM=
"C:\Users\LOREN\venvs\gpu\Scripts\python.exe" run_with_adb.py session.py --auto --model yolo11m.pt --only "STAND ABOVE" --climb-confirm --climb-stick 0.5 --climb-first 1.0 --climb-max 10 --above-tilt -90 --hover-only --voice --simple
"C:\Users\LOREN\venvs\gpu\Scripts\python.exe" m06_ladder.py
pause
