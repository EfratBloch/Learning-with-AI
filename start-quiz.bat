@echo off
REM Double-click this file to start the quiz site (Windows).
REM It opens the project folder, turns on .venv and runs run.py.
cd /d "%~dp0"
if not exist ".venv\Scripts\activate.bat" (
  echo .venv was not found. See "Setup" in README.md.
  pause
  exit /b
)
call .venv\Scripts\activate.bat
python run.py
pause
