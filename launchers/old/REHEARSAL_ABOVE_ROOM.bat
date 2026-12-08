@echo off
rem FROM ABOVE IN THE ROOM (8.12, Gabi 7.12 [10:04]: "put it up high and walk around the room - you will see other problems,
rem only the hat is seen"). NO FLYING: drone ON, propellers NOT spinning, placed HIGH (wardrobe / shelf ~2 m).
rem Tilt the camera DOWN in DJI Fly (gimbal slider) so it sees the floor where you walk. The laptop only WATCHES (--dry).
rem Walk slowly around for 1 min with the turban, turn your back twice, stand right under it, sit down once. Esc = end.
cd /d "%~dp0..\..\1_CODE"
set DRONE_SIM=
"C:\Users\LOREN\venvs\gpu\Scripts\python.exe" run_with_adb.py m06_follow.py --live --dry --colour --model yolo11m.pt
pause
