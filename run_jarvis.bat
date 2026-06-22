@echo off
REM Minimal JARVIS Launcher for Windows
REM Run this file to start JARVIS from the project folder

cd /d "%~dp0"
echo Running from: %CD%

echo.
echo Checking virtual environment...
if not exist ".venv\Scripts\python.exe" (
    echo ERROR: .venv virtual environment not found.
    echo Run this from the project directory and make sure .venv exists.
    pause
    exit /b 1
)

echo Starting JARVIS in text mode...
if "%~1"=="" (
    ".venv\Scripts\python.exe" main.py --mode text
) else (
    ".venv\Scripts\python.exe" main.py %*
)

echo.
echo JARVIS exited with code %ERRORLEVEL%
pause