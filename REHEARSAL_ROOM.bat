@echo off
rem ROOM REHEARSAL (8.12): STAND TEST only = 1 min hover while you stand still. For a small room.
rem Drone stays at take-off height (~1.2 m) - do NOT climb to 2 m in a room (ceiling suction). Walker 2-2.5 m away, >= 1 m from walls.
rem Safety: phone in hand, DJI Fly Manual Control, battery > 40 %%, Esc = hover, FORCE_LAND.bat any time.
cd /d "%~dp01_CODE"
set DRONE_SIM=
"C:\Users\LOREN\venvs\gpu\Scripts\python.exe" run_with_adb.py session.py --auto --model yolo11m.pt --only "STAND TEST" --no-slide
"C:\Users\LOREN\venvs\gpu\Scripts\python.exe" m06_ladder.py
pause
