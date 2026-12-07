@echo off
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (
    echo Python launcher was not found. Install Python 3.11 or 3.12 from python.org.
    pause
    exit /b 1
)
py -3.12 -m venv .venv
if errorlevel 1 py -3.11 -m venv .venv
if errorlevel 1 (
    echo Could not create virtual environment. Ensure Python 3.11 or 3.12 is installed.
    pause
    exit /b 1
)
".venv\Scripts\python.exe" -m pip install --upgrade pip
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 (
    echo Dependency installation failed. Check the error above.
    pause
    exit /b 1
)
echo.
echo Setup complete. Double-click run.bat to start the converter.
pause
