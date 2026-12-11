@echo off
rem FLIGHT DAY: ONE guided program, step by step (7.12). Print 4_DOCUMENTS\WALKING_CARD.pdf for the user first.
rem Safety as always: phone in hand, DJI Fly Manual Control, battery > 40 %%, Esc = hover, FORCE_LAND.bat any time.
cd /d "%~dp0..\..\1_CODE"
set DRONE_SIM=
"C:\Users\LOREN\venvs\gpu\Scripts\python.exe" flight_day.py
pause
