@echo off
rem TEST SET 11.12 (LOCKED) - the same tests every field day. Words/timing/settings live in 1_CODE\test_set.py (one source).
rem Full list + PASS numbers: 2_MILESTONES\TEST_SET_LOCKED_11.12.md.   FIELD_TODAY.bat stays as the archive.
set "PY=C:\Users\LOREN\venvs\gpu\Scripts\python.exe"
cd /d "%~dp01_CODE"
set DRONE_SIM=
:ceil
rem 16.12 (Dareen): every test climbs to CEILING - 50 cm (max 3 m; test 2 max 4 m) and never above CEILING - 20 cm.
set CEIL=
set OUT=N
set /p CEIL=CEILING height in METRES - measure it (e.g. 3 or 3.2). OUTDOORS: type O : 
if "%CEIL%"=="" goto ceil
rem 18.12 OUTDOORS (Yarkon): no ceiling -> 10 m for the checks, tests fly at 3.5 m
if /i "%CEIL%"=="O" (set OUT=Y& set CEIL=10)
rem metres (3 / 3.2 / 2,8) -> cm; a number >= 20 is taken as cm already
set "CEIL=%CEIL:,=.%"
set M=0& set D=
for /f "tokens=1,2 delims=." %%a in ("%CEIL%") do (set M=%%a& set D=%%b)
set D=%D%00
set D=%D:~0,2%
set /a M=M 2>nul
if %M% GEQ 20 (set /a CEIL=M) else (set /a CEIL=M*100+1%D%-100)
if %CEIL% LSS 230 (echo  Under 2.3 m - too low to fly from above. Type the height in metres, e.g. 3.2 & pause & goto ceil)
set /a TGT=CEIL-50
if %TGT% GTR 300 set TGT=300
if /i "%OUT%"=="Y" set TGT=350
set /a STP=TGT+30
set /a TGT2=CEIL-50
if %TGT2% GTR 400 set TGT2=400
set /a STP2=TGT2+30
rem 16.12: AUTOMATIC height from the 18 cm floor marker (0.6 m in front of the drone). N = the keys (Space / K) like before.
set AH=N
set AHX=
set AHX2=
if %CEIL% GEQ 280 set /p AH=Ceiling high enough + marker on the floor 1 m in front of the drone? Automatic height Y/N (Y if the marker is there): 
if /i "%AH%"=="Y" (set "AHX=--auto-height %TGT%"& set "AHX2=--auto-height %TGT2%")
set NM=N
set MT=
set /p NM=NEW YOLO (replay) for all camera-down tests? Y = recommended (flew fine 17.12, test 1N). Y/N: 
if /i "%NM%"=="Y" set "MT=--model-top ..\3_EVIDENCE\topview_yolo\runs\yolo11m_replay\weights\best.pt"
if /i "%NM%"=="Y" (set "AHX=%AHX% --model-top ..\3_EVIDENCE\topview_yolo\runs\yolo11m_replay\weights\best.pt"& set "AHX2=%AHX2% --model-top ..\3_EVIDENCE\topview_yolo\runs\yolo11m_replay\weights\best.pt")
:menu
cls
echo ==================== TEST SET - ALL FROM ABOVE ====================
if /i "%OUT%"=="Y" echo  *** OUTDOORS: tests fly at %TGT% cm. Empty lawn, nobody within 15 m, land at once if it drifts more than 1 m ***
echo  CEILING %CEIL% cm -^> tests climb to %TGT% cm (test 2: %TGT2% cm), never above %STP% cm. Automatic height: %AH%. NEW YOLO: %NM%. Wrong? close and restart.
echo  Phone in hand (DJI Fly, Manual Control). Side phone recording. Esc = stop. FORCE_LAND.bat = land now.
echo  Battery: below 30 %% it will NOT take off; at 15 %% it lands by itself.
echo.
echo  ** NEXT DAY (20.12 plan): 0 CHECK, GT (camera table test, no flight), S2 (speed both ways, 0.20-0.35), then NW x3 + 4B x3 ALTERNATING = MAIN TEST, then NW x2 + NWF x2 ALTERNATING (cap 0.25 vs 0.35), then 3D + 3OLD, then M ONCE. Write the WIND down.
echo.
echo  0  CHECK         on the ground, no flight (pull the cable once: freeze stop must fire)
echo  GT CAMERA TABLE TEST  drone ON THE TABLE, motors OFF: fast tilt to -60 x3 from different start angles; read the angle on DJI Fly
echo  NW NEW WALK = MAIN TEST  walk of 4 with ALL 19.12 fixes: YOLO input 960, re-lock, head steering, dead band 0.21 m. A/B vs 4B. GOAL: following 80 %%+, 0 wrong person
echo  4B WALK BASELINE  test 4 as flown 19.12 (old dead band 0.08, YOLO 640, box steering) - the B of the NW A/B
echo  3OLD STEPS, OLD DEAD BAND  3D with the 19.12 dead band (0.08 = 0.51 m) - A/B vs 3D (new 0.21 m). Goal 7/9 settled
echo  NWF NEW WALK FAST  NW + push cap 0.35 (~1 m/s, gain 1.0) - A/B vs NW (cap 0.25 = ~0.6 m/s). GOAL: following higher than NW, no swing past her
echo  S2 SPEED BOTH WAYS  sticks 0.20 / 0.25 / 0.30 / 0.35, each + then -, sideways then forward/back - where does the Neo start moving, is back = forward?
echo  --- the flight day, IN THIS ORDER (number = order) ---
echo  1  STAND         user stands still in front of the drone (camera -60), at %TGT% cm, 60 s
echo  1N STAND DOWN NEW  test 1 straight down (-90) with the NEW top-view YOLO (today -90 = 0 %%) - A/B vs 1
echo  1R TARGET RANGE   hover ~3 m, camera -45; Nimer puts the marker at 3 m, 5 m, 7 m in front (15 s each)
echo  M  MISSION       NEW 18.12 (integration): follows you 40 s, then hovers + guides you to the floor marker by voice
echo  1G GUIDE TO TARGET  NEW 18.12: hover, camera -45, marker 3-4 m in front; the voice guides the user to it (back to the drone). F1G / F1R / F1N = full screen (height H logged) - fair A/B with 1G / 1R / 1N
echo  S  SPEED         NEW: drone slides by itself 0.15/0.25/0.40, sideways then forward, 3 s each. 3 m free all round, user far away
echo  2  STAND HIGH    the same at ~4 m (FULL SCREEN, the height is logged; Space until H = 4.0) - only if the ceiling is 4.5 m or more
echo  2X5 STAND HIGH ~5 m - OUTDOORS ONLY (height ladder: 3.5 -^> 5 -^> 7 m)
echo  2X STAND VERY HIGH ~7 m - OUTDOORS ONLY, little wind, full screen; climbs by the H on the screen, stops at 7 m
echo  2X10 STAND ~10 m - OUTDOORS ONLY, ONLY if 2X (7 m) still found you; wind must be weak
echo  3  STEPS (OLD)   3 away, 3 right, 3 left, one BEEP per step - OLD slide = baseline
echo  3M STEPS + PUSH test 3 with minimum push 0.18 / cap 0.25, NO brake (A/B vs 3D)
echo  3D STEPS+BRAKE  3M + brake (D term) = the NEW default of all tests
echo  4  WALK          30 s slow, then 30 s normal speed, 60 s (new slide, cap 0.25)
echo  4W WALK FAST     the walk of 4 with cap 0.35 (~1 m/s) + brake - big room
echo  4P WALK + PREDICT  4W + prediction: the drone estimates his walking speed and moves with him (NEW 16.12)
echo  5  OUT AND BACK  walk out of the picture left, come back; then right, 60 s
echo  6  LOOK STEEP    drone HOVERS still (~3 m), camera -60; user 1 m in front, small steps only (voice), 60 s
echo  7  TWO VIEWS     camera -60, switches to -90 when the user comes under, back when he walks ahead (walk of 4)
echo  8  STEPS + TURBAN FIRST   test 3 again with the turban backup (only if 3 was below 80 %%)
echo  9  FREE WALK     walk however you like, 60 s
echo  --- later day ---
echo  10 CROSSING      a helper walks past the user 3 times (needs a 3rd person)
echo.
echo  F + number = the same test with DJI Fly in FULL SCREEN (F1 F3 F4 F5 F7 F9 F10). The laptop says when to switch.
echo  H  HEIGHT SWEEP  3D at 2.5 / 3.5 / 4.5 m = 3 short flights (automatic height; 4.5 m only if ceiling 5 m+)
echo  HY STEPS 2.5 m + HYSTERESIS  NEW 18.12: 2.5 m steps, push restarts only beyond 0.12 (A/B vs H 2.5 m = the swing fix)
echo  MW STEPS 2.5 m + MOVE-AND-WAIT  NEW 18.12 night: one sized push, wait 0.75 s (A/B vs H and HY at 2.5 m)
echo  MW3 STEPS 3.5 m + MOVE-AND-WAIT  (A/B vs H 3.5 m)
echo  SP SHORT PUSHES  NEW 19.12: 0.18 and 0.20 for 0.3 / 0.6 / 1.0 s - how far ONE short push moves it (for move-and-wait + simulator)
echo  SPF SHORT PUSHES FORWARD  NEW 19.12: the same as SP but forward/back (side vs forward: is one axis lazier?)
echo  HV HOVER BASELINE  NEW 19.12: stand still under it 60 s at 3.5 m, the code sends NO sticks (drift = wind/drone, not us)
echo  HV5 SAME AT 5 m  NEW 19.12: phone UPRIGHT, stand still 60 s, code sends NO sticks (is detection worse higher?)
echo  HV7 SAME AT 7 m  NEW 19.12: BIG 36 cm marker 1 m in front, stand still 60 s, no sticks
echo  HV7S  7 m with the SMALL 18 cm marker at 1 m (if the big one is not there)
echo  4H / 9H  WALK / FREE WALK steering on the TURBAN (like TH, best steps today: 5/9, 0 overshoot)  NEW 19.12
echo  TK BOX + LOWER GAIN  NEW 19.12: steps, box centre, gain 0.36 = same as TH. TK like TH = gain was the cause; TK overshoots = the turban anchor
echo  H7 / TH7  STEPS AT 7 m  NEW 19.12: BIG 36 cm marker 1 m in front; H7 = old box steering, TH7 = turban steering
echo  PB STEPS 3.5 m + PREDICTIVE BRAKING  NEW 19.12: push on where you WILL be in 0.3 s (A/B vs H3; same 20 presses)
echo  TH STEPS 3.5 m + STEER ON THE TURBAN  NEW 19.12: shadow fix - steers on your turban, not the box (A/B vs H3; 20 presses)
echo  H3 STEPS AT 3.5 m  one flight of the height sweep at 3.5 m only (automatic height) - OUTDOORS / quick A2
echo  R  RESULTS       today's numbers
echo  X  exit
echo.
set /p C=Choose: 
if "%C%"=="0" ("%PY%" test_set.py --check & "%PY%" run_with_adb.py log_run.py preflight.py & "%PY%" run_with_adb.py log_run.py auto_ground_check.py)
if /i "%C%"=="GT" (echo  Drone ON THE TABLE, motors OFF, DJI Fly camera view open. 3 tries, read the angle each time. & for %%G in (1 2 3) do ("%PY%" gimbal.py to -60 --fast & pause))
if /i "%C%"=="NW" "%PY%" test_set.py --run 4 --extra "--climb-target %TGT% --climb-stop-cm %STP% %AHX% --top-imgsz 960 --steer-head"
if /i "%C%"=="4B" "%PY%" test_set.py --run 4 --extra "--climb-target %TGT% --climb-stop-cm %STP% %AHX% --ovh-dead 0.08"
if /i "%C%"=="3OLD" "%PY%" test_set.py --run 3D --extra "--climb-target %TGT% --climb-stop-cm %STP% %AHX% --ovh-dead 0.08"
if /i "%C%"=="NWF" "%PY%" test_set.py --run 4W --extra "--climb-target %TGT% --climb-stop-cm %STP% %AHX% --top-imgsz 960 --steer-head"
if /i "%C%"=="S2" (echo. & echo  TEST S2, SPEED BOTH WAYS: USER stand FAR away. The drone moves by itself. 4 m free all round. & echo. & "%PY%" run_with_adb.py session.py --auto --model yolo11m.pt --only "STICK LADDER" --no-enrol --ladder-axis side --ladder-values 0.20,0.25,0.30,0.35 --simple & "%PY%" stick_ladder.py --latest --height 1.5 & echo. & echo  NOW THE FORWARD/BACK RUN - land is done? battery OK? & pause & "%PY%" run_with_adb.py session.py --auto --model yolo11m.pt --only "STICK LADDER" --no-enrol --ladder-axis fwd --ladder-values 0.20,0.25,0.30,0.35 --simple & "%PY%" stick_ladder.py --latest --height 1.5)
if /i "%C%"=="SP" (echo. & echo  TEST SP, SHORT PUSHES: USER stand FAR away. Drone makes 12 short side pushes by itself, ~1 min. 3 m free all round. & echo. & "%PY%" run_with_adb.py session.py --auto --model yolo11m.pt --only "STICK LADDER" --no-enrol --ladder-axis side --ladder-values 0.18@0.3,0.18@0.6,0.18@1.0,0.20@0.3,0.20@0.6,0.20@1.0 --simple)
if /i "%C%"=="SPF" (echo. & echo  TEST SPF, SHORT PUSHES FORWARD: USER stand FAR away. Drone makes 12 short FORWARD/BACK pushes by itself, ~1 min. 3 m free all round. & echo. & "%PY%" run_with_adb.py session.py --auto --model yolo11m.pt --only "STICK LADDER" --no-enrol --ladder-axis fwd --ladder-values 0.18@0.3,0.18@0.6,0.18@1.0,0.20@0.3,0.20@0.6,0.20@1.0 --simple)
if /i "%C%"=="S" (echo. & echo  ====================================================== & echo   TEST S, SPEED & echo   USER: stand FAR away. The drone moves by itself. 3 m free all round. & echo  ====================================================== & echo. & "%PY%" run_with_adb.py session.py --auto --model yolo11m.pt --only "STICK LADDER" --no-enrol --ladder-axis side --ladder-values 0.15,0.25,0.40 --simple & "%PY%" stick_ladder.py --latest --height 1.5 & echo. & echo  NOW THE FORWARD RUN - land is done? battery OK? other person OK? & pause & "%PY%" run_with_adb.py session.py --auto --model yolo11m.pt --only "STICK LADDER" --no-enrol --ladder-axis fwd --ladder-values 0.15,0.25,0.40 --simple & "%PY%" stick_ladder.py --latest --height 1.5)
for %%T in (1 1N 1R 1G F1G F1R F1N M 3 3M 3D 4 4W 4P 5 6 7 8 9 10 F1 F3 F4 F5 F7 F9 F10) do if /i "%C%"=="%%T" "%PY%" test_set.py --run %%T --extra "--climb-target %TGT% --climb-stop-cm %STP% %AHX%"
if "%C%"=="2" (if %CEIL% LSS 450 (echo  Test 2 needs a ceiling of 4.5 m or more - skip it.) else ("%PY%" test_set.py --run 2 --extra "--climb-target %TGT2% --climb-stop-cm %STP2% %AHX2%"))
if /i "%C%"=="2X5" (if /i not "%OUT%"=="Y" (echo  Test 2X5 is OUTDOORS only - restart TEST_SET and type O.) else ("%PY%" test_set.py --run 2 --extra "--climb-target 500 --climb-stop-cm 540 --climb-max 40 --auto-height 500 %MT%"))
if /i "%C%"=="2X" (if /i not "%OUT%"=="Y" (echo  Test 2X is OUTDOORS only - restart TEST_SET and type O.) else ("%PY%" test_set.py --run 2 --extra "--climb-target 700 --climb-stop-cm 740 --climb-max 40 --auto-height 700 %MT%"))
if /i "%C%"=="2X10" (if /i not "%OUT%"=="Y" (echo  Test 2X10 is OUTDOORS only - restart TEST_SET and type O.) else ("%PY%" test_set.py --run 2 --extra "--climb-target 1000 --climb-stop-cm 1040 --climb-max 40 --auto-height 1000 %MT%"))
if /i "%C%"=="H" (for %%Z in (250 350 450) do call :sweep %%Z)
if /i "%C%"=="H3" call :sweep 350
if /i "%C%"=="H7" call :sweep 700 "--climb-max 50 --marker-cm 36"
if /i "%C%"=="TH7" call :sweep 700 "--climb-max 50 --steer-head --marker-cm 36"
if /i "%C%"=="HV" ("%PY%" test_set.py --run 1 --extra "--hover-only --auto-height 350 --climb-target 350 --climb-stop-cm 380 --climb-max 30 %MT%")
if /i "%C%"=="HV5" ("%PY%" test_set.py --run 1 --extra "--hover-only --auto-height 500 --climb-target 500 --climb-stop-cm 540 --climb-max 40 %MT%")
if /i "%C%"=="HV7" ("%PY%" test_set.py --run 1 --extra "--hover-only --auto-height 700 --climb-target 700 --climb-stop-cm 740 --climb-max 50 --marker-cm 36 %MT%")
if /i "%C%"=="HV7S" ("%PY%" test_set.py --run 1 --extra "--hover-only --auto-height 700 --climb-target 700 --climb-stop-cm 740 --climb-max 50 %MT%")
if /i "%C%"=="4H" ("%PY%" test_set.py --run 4 --extra "--climb-target %TGT% --climb-stop-cm %STP% %AHX% --steer-head")
if /i "%C%"=="9H" ("%PY%" test_set.py --run 9 --extra "--climb-target %TGT% --climb-stop-cm %STP% %AHX% --steer-head")
if /i "%C%"=="HY" call :sweep 250 "--ovh-hyst 0.04"
if /i "%C%"=="MW" call :sweep 250 "--ovh-mw"
if /i "%C%"=="MW3" call :sweep 350 "--ovh-mw"
if /i "%C%"=="PB" call :sweep 350 "--ovh-kd 0 --ovh-pred 0.3"
if /i "%C%"=="TH" call :sweep 350 "--steer-head"
if /i "%C%"=="TK" call :sweep 350 "--ovh-k 0.36"
if /i "%C%"=="R" ("%PY%" m06_ladder.py & "%PY%" track_metrics.py)
if /i not "%C%"=="X" (pause & goto menu)
goto :eof
:sweep
rem 16.12 HEIGHT SWEEP: one 3D flight at %1 cm (automatic height). Needs ceiling >= height + 50 cm.
set /a NEED=%1+50
set /a STOPC=%1+30
if %CEIL% LSS %NEED% (echo  %1 cm skipped - ceiling %CEIL% cm is too low. & goto :eof)
echo. & echo  ===== HEIGHT SWEEP: 3D at %1 cm - change the battery if needed, Nimer OK? =====
pause
"%PY%" test_set.py --run 3D --extra "--auto-height %1 --climb-target %1 --climb-stop-cm %STOPC% --climb-max 30 %MT% %~2"
goto :eof
