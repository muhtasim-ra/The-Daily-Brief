@echo off
rem Tests your Gemini API key. The key is never shown or saved by this file.
cd /d "%~dp0"
set "PY=python"
if exist ".venv\Scripts\python.exe" set "PY=.venv\Scripts\python.exe"
if defined GEMINI_API_KEY (
    echo Testing the key already saved on this computer...
) else (
    set /p "GEMINI_API_KEY=Paste your Gemini API key and press Enter: "
)
"%PY%" main.py --check-key
set "RESULT=%errorlevel%"
if not defined CI pause
exit /b %RESULT%
