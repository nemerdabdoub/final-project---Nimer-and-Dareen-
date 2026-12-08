@echo off
rem FROM ABOVE IN THE ROOM, FLYING (8.12). Ceiling 2.6 m. Put TAPE on the wall: GREEN at 2.0 m, RED at 2.1 m (never above red).
rem Drone on the floor, camera facing the chair. You SIT on a low chair 2 m in front of it, turban on, laptop on a chair beside you.
rem 1) takes off by itself (~1.5 m)  2) climbs by itself 1.5 s  3) laptop asks: HEIGHT OK?  SPACE = 0.5 s higher, wait 5 s = OK
rem    (max 3 s of climbing in total, then it stops by itself)  4) camera tilts down -30  5) STAND 1 min (sit still)
rem 6) STEP test: stand up, HALF steps (~35 cm) on the beeps  7) lands by itself, numbers printed.
rem The height on the laptop is an ESTIMATE (no height reading exists) - trust the tape on the wall.
rem Battery > 40 %%, >= 1 m from walls. Esc = hover, FORCE_LAND.bat any time.
cd /d "%~dp0..\..\1_CODE"
set DRONE_SIM=
"C:\Users\LOREN\venvs\gpu\Scripts\python.exe" run_with_adb.py session.py --auto --model yolo11m.pt --only "STAND ABOVE,STEP ABOVE" --no-slide --climb-max 3 --climb-confirm --voice --simple
"C:\Users\LOREN\venvs\gpu\Scripts\python.exe" m06_ladder.py
pause
