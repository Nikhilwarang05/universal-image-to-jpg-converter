@echo off
setlocal
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo Virtual environment not found. Run setup.bat first.
    pause
    exit /b 1
)

".venv\Scripts\python.exe" -m pip install --upgrade pyinstaller
if errorlevel 1 (
    echo Could not install PyInstaller.
    pause
    exit /b 1
)

".venv\Scripts\python.exe" -m PyInstaller --noconfirm --clean --windowed --name UniversalImageToJPG --collect-all rawpy --collect-all pillow_heif --collect-all pillow_avif --collect-all tkinterdnd2 main.py
if errorlevel 1 (
    echo.
    echo Build failed. Review the errors above.
    pause
    exit /b 1
)

if exist "dist\UniversalImageToJPG_Windows_x64.zip" del "dist\UniversalImageToJPG_Windows_x64.zip"
powershell -NoProfile -ExecutionPolicy Bypass -Command "Compress-Archive -Path 'dist\UniversalImageToJPG' -DestinationPath 'dist\UniversalImageToJPG_Windows_x64.zip' -Force"

echo.
echo Build complete.
echo Application folder: dist\UniversalImageToJPG
echo Portable ZIP: dist\UniversalImageToJPG_Windows_x64.zip
pause
