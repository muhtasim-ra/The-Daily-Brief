@echo off
echo ===================================================
echo   Setup The Daily Brief Automation (Task Scheduler)
echo ===================================================

set /p UserKey="Please enter your Gemini API Key: "
setx GEMINI_API_KEY "%UserKey%"
echo [Info] API Key saved to your User Environment!

:: Path to the script
set BATCH_RUNNER=%~dp0run_daily_brief.bat

:: Create a launcher script to ensure it runs from the correct folder
echo @echo off > "%BATCH_RUNNER%"
echo cd /d "%~dp0" >> "%BATCH_RUNNER%"
echo python main.py >> "%BATCH_RUNNER%"

echo [Info] Created invisible runner script at %BATCH_RUNNER%

:: Create a more robust scheduled task 
:: /sc daily /st 06:00 creates the 6 AM schedule.
:: /Z (if we were using xml) handles the wake, but we can do a workaround.

echo ^<?xml version="1.0" encoding="UTF-16"?^> > "%~dp0task.xml"
echo ^<Task version="1.2" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task"^> >> "%~dp0task.xml"
echo   ^<Triggers^> >> "%~dp0task.xml"
echo     ^<CalendarTrigger^> >> "%~dp0task.xml"
echo       ^<StartBoundary^>2024-01-01T06:00:00^</StartBoundary^> >> "%~dp0task.xml"
echo       ^<ScheduleByDay^> >> "%~dp0task.xml"
echo         ^<DaysInterval^>1^</DaysInterval^> >> "%~dp0task.xml"
echo       ^</ScheduleByDay^> >> "%~dp0task.xml"
echo     ^</CalendarTrigger^> >> "%~dp0task.xml"
echo   ^</Triggers^> >> "%~dp0task.xml"
echo   ^<Settings^> >> "%~dp0task.xml"
echo     ^<StartWhenAvailable^>true^</StartWhenAvailable^> >> "%~dp0task.xml"
echo     ^<WakeToRun^>true^</WakeToRun^> >> "%~dp0task.xml"
echo   ^</Settings^> >> "%~dp0task.xml"
echo   ^<Actions Context="Author"^> >> "%~dp0task.xml"
echo     ^<Exec^> >> "%~dp0task.xml"
echo       ^<Command^>%BATCH_RUNNER%^</Command^> >> "%~dp0task.xml"
echo     ^</Exec^> >> "%~dp0task.xml"
echo   ^</Actions^> >> "%~dp0task.xml"
echo ^</Task^> >> "%~dp0task.xml"

schtasks /create /tn "The Daily Brief Aggregator" /xml "%~dp0task.xml" /f
del "%~dp0task.xml"

echo ===================================================
echo Success! The Daily Brief will now automatically run 
echo every morning at 6:00 AM. 
echo If your PC is asleep at 6 AM, the task will run
echo the moment you wake it up and log in!
echo ===================================================
pause
