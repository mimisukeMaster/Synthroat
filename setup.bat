@echo off
cd /d "%~dp0"
echo [1/2] Creating isolated Python environment (.venv) ...
where py >nul 2>nul
if %errorlevel%==0 (py -3 -m venv .venv) else (python -m venv .venv)
if not exist ".venv\Scripts\python.exe" (
  echo Failed to create venv. Please install Python 3.10+ from python.org.
  pause
  exit /b 1
)
echo [2/2] Installing packages (numpy, sounddevice, PySide6) ...
".venv\Scripts\python.exe" -m pip install --upgrade pip
".venv\Scripts\python.exe" -m pip install -r requirements.txt
echo.
echo Done. Double-click run.bat to start Synthroat.
pause
