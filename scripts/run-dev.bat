@echo off
cd /d "%~dp0.."
if not exist ".venv\Scripts\python.exe" (
  echo First run: setting up the development environment ...
  call "%~dp0setup-dev.bat" --no-pause
  if errorlevel 1 (
    pause
    exit /b 1
  )
)
".venv\Scripts\python.exe" main.py --dev
if errorlevel 1 pause
