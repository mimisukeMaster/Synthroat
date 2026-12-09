@echo off
cd /d "%~dp0.."
if not exist ".venv\Scripts\python.exe" (
  echo Please run scripts\setup-dev.bat first.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" main.py --dev
if errorlevel 1 pause
