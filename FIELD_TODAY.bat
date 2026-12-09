@echo off
rem FIELD TODAY 8.12 with Nimer (hall, ceiling 4 m or more). ONE menu. Plan: 2_MILESTONES\FIELD_PLAN_08.12_with_Nimer.md
set "PY=C:\Users\LOREN\venvs\gpu\Scripts\python.exe"
cd /d "%~dp01_CODE"
set DRONE_SIM=
:menu
cls
echo ==================== FIELD TODAY (with Nimer) ====================
echo  Every flight: phone in Nimer's hand (DJI Fly, Manual Control), battery 60 %% or more,
echo  side camera filming, Esc = hover, FORCE_LAND.bat = land now.
echo.
echo  1  CHECK          - pre-flight + camera tilt check, automatic (no questions)
echo  2  LEVEL LADDER   - TURNING ONLY (no slide): stand 1 min, then steps  (x2)
echo  3  ABOVE: STAND   - HIGH ROOM: starts ~1.5 m, then SPACE +0.5 s each until ~3 m, K
echo  4  ABOVE: STEPS   - HIGH ROOM: starts ~1.5 m, then SPACE +0.5 s each until ~3 m, K
echo  5  OUT OF PICTURE - walk out left/right, does it find you again?       (x2)
echo  7  LOW CEILING ABOVE: STAND - climb only 4 s (~2.1 m), ceiling 3-4 m      (x2)
echo  8  LOW CEILING ABOVE: STEPS - climb only 4 s (~2.1 m)                      (x2)
echo  9  LEVEL LADDER + PROFILE B (smarter re-find) - same as 2, for A/B   (x1)
echo  10 LOW CEILING ABOVE: STEPS FASTER - like 8, follow 1.6x gain, max stick 0.25   (x1)
echo  11 DELAY x10 + TURN SPEED - takes off by itself, turns 10 short times at a STILL scene, lands (nobody needed)
echo  6  RESULTS        - today's numbers (no flying)
echo  0  exit
echo ==================================================================
set "C="
set /p C=Type a number and press Enter: 
if "%C%"=="1" ("%PY%" run_with_adb.py log_run.py preflight.py & "%PY%" run_with_adb.py log_run.py auto_ground_check.py)
if "%C%"=="2" "%PY%" run_with_adb.py session.py --auto --model yolo11m.pt --only "STAND TEST,STEP TEST" --no-slide --voice --simple
if "%C%"=="3" "%PY%" run_with_adb.py session.py --auto --model yolo11m.pt --only "STAND ABOVE" --stand --climb-confirm --climb-stick 0.5 --climb-first 0.5 --climb-target 300 --climb-stop-cm 340 --climb-max 14 --above-tilt -90 --hover-only --voice --simple --lock-under
if "%C%"=="4" "%PY%" run_with_adb.py session.py --auto --model yolo11m.pt --only "STEP ABOVE" --stand --climb-confirm --climb-stick 0.5 --climb-first 0.5 --climb-target 300 --climb-stop-cm 340 --climb-max 14 --above-tilt -90 --overhead --voice --simple --turban-steer --lock-under
if "%C%"=="7" "%PY%" run_with_adb.py session.py --auto --model yolo11m.pt --only "STAND ABOVE" --stand --climb-confirm --climb-stick 0.5 --climb-first 4.0 --climb-target 210 --climb-stop-cm 250 --climb-max 4.5 --above-tilt -90 --hover-only --voice --simple --lock-under
if "%C%"=="8" "%PY%" run_with_adb.py session.py --auto --model yolo11m.pt --only "STEP ABOVE" --stand --climb-confirm --climb-stick 0.5 --climb-first 4.0 --climb-target 210 --climb-stop-cm 250 --climb-max 4.5 --above-tilt -90 --overhead --voice --simple --turban-steer --lock-under
if "%C%"=="9" "%PY%" run_with_adb.py session.py --auto --model yolo11m.pt --only "STAND TEST,STEP TEST" --no-slide --voice --simple --gallery --kd 0.1 --predict --search-lost --kd-fwd 0.2
if "%C%"=="10" "%PY%" run_with_adb.py session.py --auto --model yolo11m.pt --only "STEP ABOVE" --stand --climb-confirm --climb-stick 0.5 --climb-first 4.0 --climb-target 210 --climb-stop-cm 250 --climb-max 4.5 --above-tilt -90 --overhead --voice --simple --ovh-k 0.8 --ovh-max 0.25 --turban-steer --lock-under
if "%C%"=="11" "%PY%" run_with_adb.py session.py --auto --model yolo11m.pt --only "DELAY TEST,TURN SPEED TEST" --voice --simple
if "%C%"=="5" "%PY%" run_with_adb.py m06_follow.py --live --colour --model yolo11m.pt --search-lost
if "%C%"=="6" "%PY%" m06_ladder.py
if not "%C%"=="0" (pause & goto menu)
