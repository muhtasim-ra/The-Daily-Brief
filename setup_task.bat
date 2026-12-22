@echo off
rem Saves your Gemini key on this computer and builds the paper every day at 6:00 AM.
cd /d "%~dp0"
if not defined GEMINI_API_KEY (
    set /p "GEMINI_API_KEY=Paste your Gemini API key and press Enter: "
)
if not defined GEMINI_API_KEY (
    echo No key was entered, so nothing was changed.
    if not defined CI pause
    exit /b 1
)
setx GEMINI_API_KEY "%GEMINI_API_KEY%" >nul
if errorlevel 1 goto failed

set "BRIEF_RUNNER=%~dp0run_daily_brief.bat"
powershell -NoProfile -Command "$ErrorActionPreference='Stop'; $a = New-ScheduledTaskAction -Execute $env:BRIEF_RUNNER; $t = New-ScheduledTaskTrigger -Daily -At '06:00'; $s = New-ScheduledTaskSettingsSet -StartWhenAvailable -WakeToRun -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries; Register-ScheduledTask -TaskName 'The Daily Brief Aggregator' -Action $a -Trigger $t -Settings $s -Force | Out-Null"
if errorlevel 1 goto failed

echo Done. The Daily Brief will be built every day at 6:00 AM.
echo If the PC is off at 6:00, it is built when you next log in.
if not defined CI pause
exit /b 0

:failed
echo Setup FAILED. The daily run was not scheduled. See the message above.
if not defined CI pause
exit /b 1
