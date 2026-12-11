@echo off
rem FIELD TODAY 8.12 with Nimer (hall, ceiling 4 m or more). ONE menu. Plan: 2_MILESTONES\FIELD_PLAN_08.12_with_Nimer.md
set "PY=C:\Users\LOREN\venvs\gpu\Scripts\python.exe"
cd /d "%~dp01_CODE"
set DRONE_SIM=
:menu
cls
echo ==================== FIELD TODAY 10.12 ====================
echo  Every flight: phone camera RECORDING first. Phone in the pilot's hand (DJI Fly, Manual Control).
echo  Battery 60 %% or more (below 55 %% it will NOT take off). Esc = stop (works in this window too).
echo  Battery 30 %% in the air = it ends the test and lands by itself. FORCE_LAND.bat = land now.
echo  FROM ABOVE (3,4,7,8,10): locks the person under it ONCE; when lost it slides slowly to the turban
echo  and says "Come back under me". Today plan: 2_MILESTONES\FLIGHT_DAY_10.12_SHORT.md
echo.
echo  1  CHECK          - pre-flight + camera tilt check, automatic (no questions)
echo  2  LEVEL LADDER   - TURNING ONLY (no slide): stand 1 min, then steps  (x2)
echo  3  ABOVE: STAND   - HIGH ROOM: starts ~1.5 m, then SPACE +0.5 s each until ~3 m, K
echo  4  ABOVE: STEPS   - HIGH ROOM: starts ~1.5 m, SPACE +0.5 s each until ~3 m, K
echo  5  OUT OF PICTURE - walk out left/right, does it find you again?       (x2)
echo  7  LOW CEILING ABOVE: STAND - climb only 4 s (~2.1 m), ceiling 3-4 m      (x2)
echo  8  LOW CEILING ABOVE: STEPS - climb only 4 s (~2.1 m)                      (x2)
echo  9  LEVEL LADDER + PROFILE B (smarter re-find) - same as 2, for A/B   (x1)
echo  10 LOW CEILING ABOVE: STEPS FASTER - like 8, follow 1.6x gain, max stick 0.25   (x1)
echo  12 HIGH FULL TRACKER ~1.9 m - user ~2.5 m in front, camera -20 deg + follows up/down, 2 m free behind
echo  11 DELAY x10 + TURN SPEED - turns 10 short times at a STILL scene, lands (nobody needed)
echo  13 STICK LADDER (10.12 fix) - turns by itself at sticks 0.08-0.25, STILL textured wall, nobody in view, lands; prints the table
echo  14 TURN TEST A = ZONE control (10.12 fix) - walk an ARC around the drone, 40 s       (x2, then 15)
echo  15 TURN TEST B = old P control - same walk, for the A/B comparison                   (x2)
echo  16 FORWARD LADDER - camera turns straight DOWN, drone moves fwd/back by itself at 0.10-0.25, 2 m FREE front AND back, textured floor
echo  17 ABOVE: STEPS + TURBAN FIRST (11.12) - like 4, keeps steering on the turban up to 60 s when YOLO is blind (A/B vs 4)
echo  6  RESULTS        - today's numbers: following %%, losses, recovery time, longest, ID changes (no flying)
echo  0  exit
echo ==================================================================
set "C="
set /p C=Type a number and press Enter: 
if "%C%"=="1" ("%PY%" run_with_adb.py log_run.py preflight.py & "%PY%" run_with_adb.py log_run.py auto_ground_check.py)
if "%C%"=="2" "%PY%" run_with_adb.py session.py --auto --model yolo11m.pt --only "STAND TEST,STEP TEST" --no-slide --voice --simple
if "%C%"=="3" "%PY%" run_with_adb.py session.py --auto --model yolo11m.pt --only "STAND ABOVE" --stand --climb-confirm --climb-stick 0.5 --climb-first 0.5 --climb-target 300 --climb-stop-cm 340 --climb-max 14 --above-tilt -90 --hover-only --voice --simple --lock-under --no-enrol
if "%C%"=="4" "%PY%" run_with_adb.py session.py --auto --model yolo11m.pt --only "STEP ABOVE" --stand --climb-confirm --climb-stick 0.5 --climb-first 0.5 --climb-target 300 --climb-stop-cm 340 --climb-max 14 --above-tilt -90 --overhead --voice --simple --turban-steer --turban-send --lock-under --no-enrol
if "%C%"=="17" "%PY%" run_with_adb.py session.py --auto --model yolo11m.pt --only "STEP ABOVE" --stand --climb-confirm --climb-stick 0.5 --climb-first 0.5 --climb-target 300 --climb-stop-cm 340 --climb-max 14 --above-tilt -90 --overhead --voice --simple --turban-steer --turban-send --lock-under --no-enrol --turban-first 60
if "%C%"=="7" "%PY%" run_with_adb.py session.py --auto --model yolo11m.pt --only "STAND ABOVE" --stand --climb-confirm --climb-stick 0.5 --climb-first 4.0 --climb-target 210 --climb-stop-cm 250 --climb-max 4.5 --above-tilt -90 --hover-only --voice --simple --lock-under --no-enrol
if "%C%"=="8" "%PY%" run_with_adb.py session.py --auto --model yolo11m.pt --only "STEP ABOVE" --stand --climb-confirm --climb-stick 0.5 --climb-first 4.0 --climb-target 210 --climb-stop-cm 250 --climb-max 4.5 --above-tilt -90 --overhead --voice --simple --turban-steer --turban-send --lock-under --no-enrol
if "%C%"=="9" "%PY%" run_with_adb.py session.py --auto --model yolo11m.pt --only "STAND TEST,STEP TEST" --no-slide --voice --simple --gallery --kd 0.1 --predict --search-lost --kd-fwd 0.2
if "%C%"=="10" "%PY%" run_with_adb.py session.py --auto --model yolo11m.pt --only "STEP ABOVE" --stand --climb-confirm --climb-stick 0.5 --climb-first 4.0 --climb-target 210 --climb-stop-cm 250 --climb-max 4.5 --above-tilt -90 --overhead --voice --simple --ovh-k 0.8 --ovh-max 0.25 --turban-steer --turban-send --lock-under --no-enrol
if "%C%"=="12" "%PY%" run_with_adb.py session.py --auto --model yolo11m.pt --only "STAND ABOVE,STEP ABOVE" --stand --climb-confirm --climb-stick 0.5 --climb-first 4.5 --climb-target 190 --climb-stop-cm 230 --climb-max 7.0 --above-tilt -20 --gimbal-follow --max-fwd 0.25 --voice --simple --gallery --kd 0.1 --predict --search-lost --kd-fwd 0.2
if "%C%"=="11" "%PY%" run_with_adb.py session.py --auto --model yolo11m.pt --only "DELAY TEST,TURN SPEED TEST" --voice --simple
if "%C%"=="13" ("%PY%" run_with_adb.py session.py --auto --model yolo11m.pt --only "STICK LADDER" --voice --simple & "%PY%" stick_ladder.py --latest & "%PY%" envelope.py)
if "%C%"=="14" "%PY%" run_with_adb.py session.py --auto --model yolo11m.pt --only "TURN TEST" --voice --simple --predict --search-lost --give-up 20 --zone 0.30,0.12,0.20
if "%C%"=="15" "%PY%" run_with_adb.py session.py --auto --model yolo11m.pt --only "TURN TEST" --voice --simple --predict --search-lost --give-up 20
if "%C%"=="16" ("%PY%" run_with_adb.py session.py --auto --model yolo11m.pt --only "STICK LADDER" --ladder-axis fwd --ladder-values 0.10,0.15,0.20,0.25 --voice --simple & "%PY%" stick_ladder.py --latest --height 1.5 & "%PY%" envelope.py)
if "%C%"=="5" "%PY%" run_with_adb.py m06_follow.py --live --colour --model yolo11m.pt --search-lost
if "%C%"=="6" ("%PY%" m06_ladder.py & "%PY%" track_metrics.py)
if not "%C%"=="0" (pause & goto menu)
