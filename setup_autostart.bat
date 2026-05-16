@echo off
REM This script adds the Charging Notifier to Windows Startup

REM Get the directory of this batch file
set "SCRIPT_DIR=%~dp0"
set "EXE_PATH=%SCRIPT_DIR%charging_notifier.exe"

REM Check if EXE exists
if not exist "%EXE_PATH%" (
    echo.
    echo ERROR: charging_notifier.exe not found!
    echo Please build the EXE first using:
    echo   pyinstaller --onefile --noconsole charging_notifier.py
    echo.
    pause
    exit /b 1
)

REM Create startup shortcut
set "STARTUP_PATH=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\Charging Notifier.lnk"

REM Use PowerShell to create the shortcut (more reliable)
powershell -Command ^
  "$WshShell = New-Object -ComObject WScript.Shell; " ^
  "$Shortcut = $WshShell.CreateShortcut('%STARTUP_PATH%'); " ^
  "$Shortcut.TargetPath = '%EXE_PATH%'; " ^
  "$Shortcut.WorkingDirectory = '%SCRIPT_DIR%'; " ^
  "$Shortcut.WindowStyle = 7; " ^
  "$Shortcut.Save()"

if %ERRORLEVEL% EQU 0 (
    echo.
    echo SUCCESS! Charging Notifier has been added to Windows Startup.
    echo It will automatically start when you next boot your PC.
    echo.
    pause
) else (
    echo.
    echo ERROR: Failed to create startup shortcut.
    echo.
    pause
    exit /b 1
)
