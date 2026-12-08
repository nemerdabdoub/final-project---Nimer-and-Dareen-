@echo off
rem OVERHEAD IN THE ROOM (8.12): the drone hovers DIRECTLY ABOVE you, camera straight down (-90), holds still 1 min.
rem 1) Drone on the blanket, your chair 1 m NEXT to it (not under it). Sit. Phone in hand, laptop beside you, voice on.
rem 2) Takes off + climbs BY ITSELF to ~190 cm (stops when the wall stickers say 190, or after 3 s), then ASKS: SPACE = higher, D = lower, K = OK. Safety: never above 230 cm by the stickers.
rem 3) Camera tilts straight down (~10 s): SLIDE your chair under the drone and sit still (head ~1.2 m, ~80 cm below it).
rem 4) 1 minute: the drone sends NO steering, it only holds its own position (= Gabi's "it stands above, stands").
rem 5) "Landing in 10 s": move out. It lands when the spot RIGHT BELOW it is clear: comes down slowly ~4 s, then presses Land.
rem NEVER stand up under the drone (only ~20 cm above your head). Battery > 40 %%.
cd /d "%~dp0..\..\1_CODE"
set DRONE_SIM=
"C:\Users\LOREN\venvs\gpu\Scripts\python.exe" run_with_adb.py session.py --auto --model yolo11m.pt --only "STAND ABOVE" --climb-confirm --climb-stick 0.5 --climb-first 3.0 --climb-target 190 --climb-max 10 --above-tilt -90 --hover-only --voice --simple
"C:\Users\LOREN\venvs\gpu\Scripts\python.exe" m06_ladder.py
pause
