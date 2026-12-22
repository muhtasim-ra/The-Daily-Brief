@echo off
rem Builds today's paper. The scheduled task runs this file.
cd /d "%~dp0"
set "PY=python"
if exist ".venv\Scripts\python.exe" set "PY=.venv\Scripts\python.exe"
"%PY%" main.py > daily_brief.log 2>&1
exit /b %errorlevel%
