@echo off
rem ONE MENU FOR THE FIELD DAY (7.12). Same safety as always: phone in hand, DJI Fly Manual Control, battery > 40 %%,
rem Esc in the window = hover, FORCE_LAND.bat any time. Plan: 2_MILESTONES\FLIGHT_DAY_SIMPLE_PLAN.md
cd /d "%~dp01_CODE"
set DRONE_SIM=
set PY="C:\Users\LOREN\venvs\gpu\Scripts\python.exe"
set /p PROFILE_B=<flight_profile_B.txt
:menu
echo.
echo ================= FLIGHT DAY =================
echo  1  Pre-flight check (phone, drone, screen)                         ~1 min
echo  2  Ground checks: camera tilt + frozen picture  (drone ON THE GROUND, props off)  ~3 min
echo  3  RUN A = flight version as it is today (auto take-off, TURN/FOLLOW/SIDE/ORBIT, auto landing)  ~6 min
echo  4  RUN B = A + improvements: %PROFILE_B%  ~6 min
echo  5  RUN B + camera auto-tilt  (ONLY if step 2 tilt = PASS)          ~6 min
echo  6  Out-of-frame test with search when lost (pilot takes off by hand, yaw only)  ~2 min
echo  7  Manual steps with SPACE: FROM ABOVE, DELAY x10, TURN SPEED, hover filming for crossings  ~10 min
echo  8  After flying: results table for all of today's runs             ~1 min
echo  0  Exit
echo ===============================================
set C=
set /p C=Choose: 
if "%C%"=="1" %PY% preflight.py
if "%C%"=="2" %PY% run_with_adb.py ground_checks.py
if "%C%"=="3" %PY% run_with_adb.py session.py --auto --model yolo11m.pt
if "%C%"=="4" %PY% run_with_adb.py session.py --auto --model yolo11m.pt %PROFILE_B%
if "%C%"=="5" %PY% run_with_adb.py session.py --auto --model yolo11m.pt %PROFILE_B% --auto-tilt
if "%C%"=="6" %PY% run_with_adb.py m06_follow.py --live --colour --model yolo11m.pt --search-lost
if "%C%"=="7" %PY% run_with_adb.py session.py --model yolo11m.pt
if "%C%"=="8" %PY% m06_control_quality.py --today
if "%C%"=="0" goto :eof
goto menu
