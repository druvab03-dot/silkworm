@echo off
cd /d "%~dp0"

if not exist ".venv\Scripts\streamlit.exe" (
    echo ERROR: The app environment is not set up.
    echo Please run setup.bat first.
    pause
    exit /b 1
)

".venv\Scripts\streamlit.exe" run app.py
if errorlevel 1 (
    echo.
    echo The app closed with an error. Check the message above.
)
pause
