@echo off
rem ONE MENU for the dorm-room tests (8.12). The single launchers live in launchers\room\.
:menu
cls
echo ==================== ROOM TESTS ====================
echo  Before: window closed, fan/AC off, drone facing the sticker wall,
echo          chair 1 m NEXT to the drone, battery 60 %% or more.
echo.
echo  1  HOVER ABOVE ME   - you sit, drone hovers above you 1 min       (S1, 3 times)
echo  2  SLIDE UNDER IT   - you slide the chair, drone moves over you   (S2, 3 times)
echo  3  LEVEL STAND+STEPS - drone in front of you at head height      (N3, with Nimer)
echo.
echo  0  exit
echo ====================================================
set "C="
set /p C=Type a number and press Enter: 
if "%C%"=="1" call "%~dp0launchers\room\1_HOVER_ABOVE_ME.bat"
if "%C%"=="2" call "%~dp0launchers\room\2_SLIDE_UNDER_IT.bat"
if "%C%"=="3" call "%~dp0launchers\room\3_LEVEL_STAND_AND_STEPS.bat"
if "%C%"=="0" exit /b
goto menu
