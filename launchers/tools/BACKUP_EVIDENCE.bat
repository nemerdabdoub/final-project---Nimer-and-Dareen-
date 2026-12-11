@echo off
REM Backup of the laptop-only folders (3_EVIDENCE = flight videos + logs, 5_LOGS) to an external drive or a cloud folder.
REM Copies only NEW files, never deletes anything on either side. Run after every field day.
REM Usage: double-click and type the destination (e.g. E:\drone_backup  or  C:\Users\<you>\OneDrive\drone_backup)
cd /d "%~dp0..\.."
set "DEST=%~1"
if "%DEST%"=="" set /p DEST=Backup folder (external drive or OneDrive folder):
if "%DEST%"=="" (echo No folder given. & pause & exit /b 1)
robocopy "3_EVIDENCE" "%DEST%\3_EVIDENCE" /E /XO /R:1 /W:1 /NP /NFL /NDL
robocopy "5_LOGS" "%DEST%\5_LOGS" /E /XO /R:1 /W:1 /NP /NFL /NDL
echo.
echo Done: new files copied to %DEST%  (nothing deleted). Check the summary lines above: "Failed" must be 0.
pause
