@echo off
rem ROOM REHEARSAL (8.12, Gabi: the ladder can be tried in the dorm): STAND 1 min + STEP test with SMALL steps.
rem Room version: start 2-2.5 m from the drone, HALF steps (~35 cm) on each beep, turning + forward/back only (no slide).
rem Drone stays at take-off height (~1.2 m) - do NOT climb to 2 m in a room (ceiling suction). >= 1 m from walls.
rem If you come too close (taller than 80 %% of the picture) the drone only turns, no forward moves (built-in safety).
rem Safety: phone in hand, DJI Fly Manual Control, battery > 40 %%, Esc = hover, FORCE_LAND.bat any time.
cd /d "%~dp0..\..\1_CODE"
set DRONE_SIM=
"C:\Users\LOREN\venvs\gpu\Scripts\python.exe" run_with_adb.py session.py --auto --model yolo11m.pt --only "STAND TEST,STEP TEST" --no-slide --simple
"C:\Users\LOREN\venvs\gpu\Scripts\python.exe" m06_ladder.py
pause
