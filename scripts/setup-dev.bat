@echo off
setlocal
cd /d "%~dp0.."
rem Everything is installed inside this folder (.tools / .python / .venv).
set "UV_PYTHON_INSTALL_DIR=%~dp0..\.python"
set "UV_CACHE_DIR=%~dp0..\.uv-cache"

echo [1/3] Preparing uv (project-local) ...
if exist ".tools\Scripts\uv.exe" goto have_uv
where py >nul 2>nul
if errorlevel 1 goto use_python
py -3 -m venv .tools
goto venv_done
:use_python
python -m venv .tools
:venv_done
if not exist ".tools\Scripts\python.exe" goto no_python
".tools\Scripts\python.exe" -m pip install --disable-pip-version-check -q uv
:have_uv
if not exist ".tools\Scripts\uv.exe" goto fail

echo [2/3] Creating .venv with a standalone Python 3.12 ...
if exist ".venv" rmdir /s /q ".venv"
".tools\Scripts\uv.exe" venv .venv --python 3.12 --python-preference only-managed
if errorlevel 1 goto fail

echo [3/3] Installing packages (numpy, sounddevice, PySide6-Essentials) ...
".tools\Scripts\uv.exe" pip install --python ".venv\Scripts\python.exe" -r requirements.txt
if errorlevel 1 goto fail

echo.
echo Done. Run scripts\run-dev.bat to start Synthroat.
pause
exit /b 0

:no_python
echo Python was not found. Please install Python 3.10+ (python.org or Anaconda) first.
pause
exit /b 1

:fail
echo Setup failed. See the messages above.
pause
exit /b 1
