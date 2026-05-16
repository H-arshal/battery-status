@echo off
REM Build script for Charging Notifier

echo.
echo ================================
echo Building Charging Notifier...
echo ================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python from https://www.python.org
    echo Make sure to check "Add Python to PATH" during installation
    pause
    exit /b 1
)

echo [1/3] Installing dependencies...
python -m pip install -r requirements.txt
if %ERRORLEVEL% NEQ 0 (
    echo ERROR: Failed to install dependencies
    pause
    exit /b 1
)

echo.
echo [2/3] Building executable...
python -m PyInstaller --onefile --noconsole --name charging_notifier charging_notifier.py
if %ERRORLEVEL% NEQ 0 (
    echo ERROR: Failed to build executable
    pause
    exit /b 1
)

echo.
echo [3/3] Copying executable to current directory...
copy "dist\charging_notifier.exe" "charging_notifier.exe"

echo.
echo ================================
echo BUILD SUCCESSFUL!
echo ================================
echo.
echo The executable is ready: charging_notifier.exe
echo.
echo Next steps:
echo 1. Run: charging_notifier.exe
echo 2. To autostart with Windows, run: setup_autostart.bat
echo.
pause
