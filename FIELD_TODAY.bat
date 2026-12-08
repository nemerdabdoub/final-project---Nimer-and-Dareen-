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
echo  3  ABOVE: STAND   - you STAND under the drone 1 min, camera down       (x3)
echo  4  ABOVE: STEPS   - you step, the drone moves over you                 (x2-3)
echo  5  OUT OF PICTURE - walk out left/right, does it find you again?       (x2)
echo  6  RESULTS        - today's numbers (no flying)
echo  0  exit
echo ==================================================================
set "C="
set /p C=Type a number and press Enter: 
if "%C%"=="1" ("%PY%" run_with_adb.py log_run.py preflight.py & "%PY%" run_with_adb.py log_run.py auto_ground_check.py)
if "%C%"=="2" "%PY%" run_with_adb.py session.py --auto --model yolo11m.pt --only "STAND TEST,STEP TEST" --no-slide --voice --simple
if "%C%"=="3" "%PY%" run_with_adb.py session.py --auto --model yolo11m.pt --only "STAND ABOVE" --stand --climb-confirm --climb-stick 0.5 --climb-first 6.0 --climb-target 300 --climb-stop-cm 340 --climb-max 14 --above-tilt -90 --hover-only --voice --simple
if "%C%"=="4" "%PY%" run_with_adb.py session.py --auto --model yolo11m.pt --only "STEP ABOVE" --stand --climb-confirm --climb-stick 0.5 --climb-first 6.0 --climb-target 300 --climb-stop-cm 340 --climb-max 14 --above-tilt -90 --overhead --voice --simple
if "%C%"=="5" "%PY%" run_with_adb.py m06_follow.py --live --colour --model yolo11m.pt --search-lost
if "%C%"=="6" "%PY%" m06_ladder.py
if not "%C%"=="0" (pause & goto menu)
