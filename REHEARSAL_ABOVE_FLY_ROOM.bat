@echo off
rem FROM ABOVE IN THE ROOM, FLYING (8.12): take-off from the floor, climbs BY ITSELF a little above your head, camera down -30,
rem then STAND 1 min + STEP test with HALF steps (~35 cm). Turning + forward/back only (no slide). Lands by itself.
rem BEFORE: measure the ceiling. Target height = your head + >= 30 cm, and >= 50 cm BELOW the ceiling (e.g. ceiling 2.6 m -> ~2.0-2.1 m).
rem CLIMB: max 3 s by itself. Phone in your hand shows H: press SPACE on the laptop (on a chair next to you) when H is right.
rem Stand 2 m in front of the drone. >= 1 m from walls. Battery > 40 %%. Esc = hover, FORCE_LAND.bat any time.
cd /d "%~dp01_CODE"
set DRONE_SIM=
"C:\Users\LOREN\venvs\gpu\Scripts\python.exe" run_with_adb.py session.py --auto --model yolo11m.pt --only "STAND ABOVE,STEP ABOVE" --no-slide --climb-max 3
"C:\Users\LOREN\venvs\gpu\Scripts\python.exe" m06_ladder.py
pause
