@echo off
cd /d "%~dp0"

echo Setting up Silkworm Disease Detector...
where python >nul 2>nul
if errorlevel 1 goto python_missing

python --version
python -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)"
if errorlevel 1 goto unsupported_python

if not exist ".venv\Scripts\python.exe" (
    python -m venv .venv
    if errorlevel 1 goto setup_failed
)

".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto setup_failed

echo.
echo Setup is complete. Double-click startapp.bat to run the app.
goto finish

:python_missing
echo ERROR: Python was not found on PATH.
echo Install Python 3.10 or newer and select "Add Python to PATH".
goto finish

:unsupported_python
echo ERROR: Python 3.10 or newer is required.
goto finish

:setup_failed
echo.
echo ERROR: Setup failed. Check the message above and try again.

:finish
pause
