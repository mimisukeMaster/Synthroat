@echo off
setlocal
cd /d "%~dp0.."
rem Everything is installed inside this folder (.tools / .python / .venv).
rem   setup-dev.bat           create .venv if missing, then install/update packages
rem   setup-dev.bat --clean   delete .venv and create it again
rem   setup-dev.bat --no-pause  do not wait for a key at the end (used by run-dev.bat)
set "UV_PYTHON_INSTALL_DIR=%~dp0..\.python"
set "UV_CACHE_DIR=%~dp0..\.uv-cache"
set "CLEAN="
set "NOPAUSE="
for %%a in (%*) do (
  if /i "%%~a"=="--clean" set "CLEAN=1"
  if /i "%%~a"=="--no-pause" set "NOPAUSE=1"
)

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

echo [2/3] Preparing .venv (standalone Python 3.12) ...
if defined CLEAN if exist ".venv" (
  rmdir /s /q ".venv"
  if exist ".venv" goto in_use
)
if exist ".venv\Scripts\python.exe" (
  echo       .venv already exists. Reusing it.
) else (
  ".tools\Scripts\uv.exe" venv .venv --python 3.12 --python-preference only-managed
  if errorlevel 1 goto fail
)

echo [3/3] Installing packages (numpy, sounddevice, PySide6-Essentials) ...
".tools\Scripts\uv.exe" pip install --python ".venv\Scripts\python.exe" -r requirements.txt
if errorlevel 1 goto fail
rem Remove download cache entries that are no longer needed.
".tools\Scripts\uv.exe" cache prune >nul 2>nul

echo.
echo Done. Run scripts\run-dev.bat to start Synthroat.
if not defined NOPAUSE pause
exit /b 0

:in_use
echo .venv could not be deleted. Close Synthroat (run-dev.bat) and try again.
goto fail_end

:no_python
echo Python was not found. Please install Python 3.10+ (python.org or Anaconda) first.
goto fail_end

:fail
echo Setup failed. See the messages above.
:fail_end
if not defined NOPAUSE pause
exit /b 1
