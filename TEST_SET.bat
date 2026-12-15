@echo off
rem TEST SET 11.12 (LOCKED) - the same tests every field day. Words/timing/settings live in 1_CODE\test_set.py (one source).
rem Full list + PASS numbers: 2_MILESTONES\TEST_SET_LOCKED_11.12.md.   FIELD_TODAY.bat stays as the archive.
set "PY=C:\Users\LOREN\venvs\gpu\Scripts\python.exe"
cd /d "%~dp01_CODE"
set DRONE_SIM=
:ceil
rem 15.12: every test climbs to CEILING - 1 m (max 3 m; test 2 max 4 m) and stops at most 40 cm above that.
set CEIL=
set /p CEIL=CEILING height in METRES - measure it (e.g. 3 or 3.2): 
if "%CEIL%"=="" goto ceil
rem metres (3 / 3.2 / 2,8) -> cm; a number >= 20 is taken as cm already
set "CEIL=%CEIL:,=.%"
set M=0& set D=
for /f "tokens=1,2 delims=." %%a in ("%CEIL%") do (set M=%%a& set D=%%b)
set D=%D%00
set D=%D:~0,2%
set /a M=M 2>nul
if %M% GEQ 20 (set /a CEIL=M) else (set /a CEIL=M*100+1%D%-100)
if %CEIL% LSS 250 (echo  Under 2.5 m - too low to fly from above. Type the height in metres, e.g. 3.2 & pause & goto ceil)
set /a TGT=CEIL-100
if %TGT% GTR 300 set TGT=300
set /a STP=TGT+40
set /a TGT2=CEIL-100
if %TGT2% GTR 400 set TGT2=400
set /a STP2=TGT2+40
:menu
cls
echo ==================== TEST SET - ALL FROM ABOVE ====================
echo  CEILING %CEIL% cm -^> tests climb to %TGT% cm (test 2: %TGT2% cm), never above %STP% cm (all in cm). Wrong? close and restart.
echo  Phone in hand (DJI Fly, Manual Control). Side phone recording. Esc = stop. FORCE_LAND.bat = land now.
echo  Battery: below 30 %% it will NOT take off; at 15 %% it lands by itself.
echo.
echo  0  CHECK         on the ground, no flight (pull the cable once: freeze stop must fire)
echo  --- the flight day, IN THIS ORDER (number = order) ---
echo  1  STAND         user stands still under the drone, at %TGT% cm, 60 s
echo  S  SPEED         NEW: drone slides by itself 0.15/0.25/0.40, sideways then forward, 3 s each. 3 m free all round, user far away
echo  2  STAND HIGH    the same at ~4 m (FULL SCREEN, the height is logged; Space until H = 4.0) - only if the ceiling is 5 m or more
echo  3  STEPS         3 away, 3 right, 3 left - the voice says each step
echo  3M STEPS + MIN PUSH   test 3 again with minimum push 0.10 (fix for "does not re-centre") - only if S showed 0.10 moves it
echo  4  WALK          30 s slow, then 30 s normal speed, 60 s  (expected to lose a walker: drone slides only ~0.09 m/s)
echo  4W WALK FAST     the walk of 4 with max slide stick 0.30 - ONLY if S showed 0.25-0.40 smooth + big room + OK
echo  5  OUT AND BACK  walk out of the picture left, come back; then right, 60 s
echo  6  LOOK STEEP    drone HOVERS still (~3 m), camera -60; user 1 m in front, small steps only (voice), 60 s
echo  7  TWO VIEWS     camera -60, switches to -90 when the user comes under, back when he walks ahead (walk of 4)
echo  8  STEPS + TURBAN FIRST   test 3 again with the turban backup (only if 3 was below 80 %%)
echo  9  FREE WALK     walk however you like, 60 s
echo  --- later day ---
echo  10 CROSSING      a helper walks past the user 3 times (needs a 3rd person)
echo.
echo  F + number = the same test with DJI Fly in FULL SCREEN (F1 F3 F4 F5 F7 F9 F10). The laptop says when to switch.
echo  R  RESULTS       today's numbers
echo  X  exit
echo.
set /p C=Choose: 
if "%C%"=="0" ("%PY%" test_set.py --check & "%PY%" run_with_adb.py log_run.py preflight.py & "%PY%" run_with_adb.py log_run.py auto_ground_check.py)
if /i "%C%"=="S" (echo. & echo  ====================================================== & echo   TEST S, SPEED & echo   USER: stand FAR away. The drone moves by itself. 3 m free all round. & echo  ====================================================== & echo. & "%PY%" run_with_adb.py session.py --auto --model yolo11m.pt --only "STICK LADDER" --ladder-axis side --ladder-values 0.15,0.25,0.40 --voice --simple & "%PY%" stick_ladder.py --latest --height 1.5 & echo. & echo  NOW THE FORWARD RUN - land is done? battery OK? other person OK? & pause & "%PY%" run_with_adb.py session.py --auto --model yolo11m.pt --only "STICK LADDER" --ladder-axis fwd --ladder-values 0.15,0.25,0.40 --voice --simple & "%PY%" stick_ladder.py --latest --height 1.5)
for %%T in (1 3 3M 4 4W 5 6 7 8 9 10 F1 F3 F4 F5 F7 F9 F10) do if /i "%C%"=="%%T" "%PY%" test_set.py --run %%T --extra "--climb-target %TGT% --climb-stop-cm %STP%"
if "%C%"=="2" (if %CEIL% LSS 500 (echo  Test 2 needs a ceiling of 5 m or more - skip it.) else ("%PY%" test_set.py --run 2 --extra "--climb-target %TGT2% --climb-stop-cm %STP2%"))
if /i "%C%"=="R" ("%PY%" m06_ladder.py & "%PY%" track_metrics.py)
if /i not "%C%"=="X" (pause & goto menu)
