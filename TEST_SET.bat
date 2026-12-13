@echo off
rem TEST SET 11.12 (LOCKED) - the same tests every field day. Words/timing/settings live in 1_CODE\test_set.py (one source).
rem Full list + PASS numbers: 2_MILESTONES\TEST_SET_LOCKED_11.12.md.   FIELD_TODAY.bat stays as the archive.
set "PY=C:\Users\LOREN\venvs\gpu\Scripts\python.exe"
cd /d "%~dp01_CODE"
set DRONE_SIM=
:menu
cls
echo ==================== TEST SET - ALL FROM ABOVE ====================
echo  Phone in hand (DJI Fly, Manual Control). Side phone recording. Esc = stop. FORCE_LAND.bat = land now.
echo  Battery: below 30 %% it will NOT take off; at 15 %% it lands by itself.
echo.
echo  0  CHECK         on the ground, no flight (pull the cable once: freeze stop must fire)
echo  --- the flight day, IN THIS ORDER (number = order) ---
echo  1  STAND         user stands still under the drone, ~3 m, 60 s
echo  2  STAND HIGH    the same at ~4 m (FULL SCREEN, the height is logged; Space until H = 4.0) - only if the ceiling is 5 m or more
echo  3  STEPS         3 away, 3 right, 3 left - the voice says each step
echo  4  WALK          30 s slow, then 30 s normal speed, 60 s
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
for %%T in (1 2 3 4 5 6 7 8 9 10 F1 F3 F4 F5 F7 F9 F10) do if /i "%C%"=="%%T" "%PY%" test_set.py --run %%T
if /i "%C%"=="R" ("%PY%" m06_ladder.py & "%PY%" track_metrics.py)
if /i not "%C%"=="X" (pause & goto menu)
