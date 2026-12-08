@echo off
rem SOLO REHEARSAL (7.12): STAND TEST + STEP TEST only, turning + forward/back, NO sideways slide.
rem Where: corridor / common room / lobby, about 8 x 5 m free floor (NOT a dorm room). Floor marks: 4_DOCUMENTS\FLIGHT_DAY_MISSION_BOOK.pdf (floor page).
rem Safety: phone in hand, DJI Fly Manual Control, battery > 40 %%, Esc = hover, FORCE_LAND.bat any time.
cd /d "%~dp0..\..\1_CODE"
set DRONE_SIM=
"C:\Users\LOREN\venvs\gpu\Scripts\python.exe" run_with_adb.py session.py --auto --model yolo11m.pt --only "STAND TEST,STEP TEST" --no-slide --simple
"C:\Users\LOREN\venvs\gpu\Scripts\python.exe" m06_ladder.py
pause
