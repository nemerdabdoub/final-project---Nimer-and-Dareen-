@echo off
rem TEST SET 11.12 (LOCKED) - the same tests every field day. Words/timing/settings live in 1_CODE\test_set.py (one source).
rem Full list + PASS numbers: 2_MILESTONES\TEST_SET_LOCKED_11.12.md.   FIELD_TODAY.bat stays as the archive.
set "PY=C:\Users\LOREN\venvs\gpu\Scripts\python.exe"
cd /d "%~dp01_CODE"
set DRONE_SIM=
:menu
cls
echo ==================== TEST SET (LOCKED 11.12) - ALL FROM ABOVE ====================
echo  Phone in hand (DJI Fly, Manual Control). Side phone video recording. Esc = stop. FORCE_LAND.bat = land now.
echo  Battery: below 30 %% it will NOT take off; at 15 %% it ends the test and lands by itself.
echo  Order: T0, A1, A2, A3 (battery 1) - A4, A6, A5 (battery 2).  A5 needs a helper.
echo.
echo  T0  CHECK      - words check + pre-flight + camera tilt check (pull the cable once: freeze stop must fire)
echo  A1  STAND      - stand still under the drone, 60 s
echo  A2  STEPS      - 3 away, 3 right, 3 left (voice says each step), 98 s
echo  A3  WALK       - 30 s SLOW, then 30 s NORMAL speed, 60 s
echo  A4  OUT+BACK   - walk out left, wait, come back; then right, 60 s
echo  A5  CROSSING   - helper walks past beside / in front / (red top), 60 s
echo  A6  FREE WALK  - walk however you like, 60 s
echo.
echo  FULL SCREEN A/B (after A1-A6 are done in normal view): A1F A2F A3F A4F A5F A6F = the same test, DJI Fly in FULL SCREEN.
echo      The laptop SAYS when to switch DJI Fly to full screen and waits for it; the code switches its settings by itself.
echo      Results + day table are made automatically after every test.
echo  R   RESULTS    - today's numbers (losses, auto/helped, following %%)
echo  0   exit
echo.
set /p C=Choose: 
if /i "%C%"=="T0" ("%PY%" test_set.py --check & "%PY%" run_with_adb.py log_run.py preflight.py & "%PY%" run_with_adb.py log_run.py auto_ground_check.py)
for %%T in (A1 A2 A3 A4 A5 A6 A1F A2F A3F A4F A5F A6F) do if /i "%C%"=="%%T" "%PY%" test_set.py --run %%T
if /i "%C%"=="R" ("%PY%" m06_ladder.py & "%PY%" track_metrics.py)
if not "%C%"=="0" (pause & goto menu)
