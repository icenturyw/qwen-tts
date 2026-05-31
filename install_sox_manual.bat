@echo off
setlocal enabledelayedexpansion
title Install SoX Manually

echo ========================================
echo   SoX Manual Installation Guide
echo ========================================
echo.
echo Chocolatey installation failed
echo Let's install SoX manually
echo.

echo Step 1: Download SoX
echo ----------------------------------------
echo.
echo Please download SoX from:
echo https://sourceforge.net/projects/sox/files/sox/14.4.2/sox-14.4.2-win32.zip/download
echo.
echo The download should start automatically in your browser
echo.

REM Try to open the download link
start https://sourceforge.net/projects/sox/files/sox/14.4.2/sox-14.4.2-win32.zip/download

echo.
echo Waiting for download...
echo Press any key after the download completes...
pause >nul

echo.
echo Step 2: Extract the ZIP file
echo ----------------------------------------
echo.
echo Please extract the downloaded ZIP file to:
echo C:\sox
echo.
echo (You can use Windows Explorer or 7-Zip)
echo.
echo Press any key after extraction is complete...
pause >nul

echo.
echo Step 3: Verify extraction
echo ----------------------------------------
echo.

if exist "C:\sox\sox.exe" (
    echo OK: Found sox.exe at C:\sox\sox.exe
) else (
    echo WARNING: sox.exe not found at C:\sox\sox.exe
    echo.
    echo Please make sure you extracted to C:\sox
    echo The folder should contain sox.exe
    echo.
    set /p "CUSTOM_PATH=Enter the path where you extracted SoX (or press Enter to skip): "
    if not "!CUSTOM_PATH!"=="" (
        set SOX_PATH=!CUSTOM_PATH!
    ) else (
        echo.
        echo Please extract the ZIP file to C:\sox and run this script again
        pause
        exit /b 1
    )
)

echo.
echo Step 4: Add to PATH
echo ----------------------------------------
echo.
echo Adding C:\sox to system PATH...
echo.

REM Check if running as administrator
net session >nul 2>&1
if errorlevel 1 (
    echo ERROR: Administrator privileges required to modify PATH
    echo.
    echo Please:
    echo   1. Right-click this file
    echo   2. Select "Run as administrator"
    echo.
    pause
    exit /b 1
)

REM Add to PATH using PowerShell
powershell -Command "[Environment]::SetEnvironmentVariable('Path', [Environment]::GetEnvironmentVariable('Path', 'Machine') + ';C:\sox', 'Machine')"

if errorlevel 1 (
    echo.
    echo ERROR: Failed to add to PATH automatically
    echo.
    echo Please add manually:
    echo   1. Right-click "This PC" - Properties
    echo   2. Advanced system settings
    echo   3. Environment Variables
    echo   4. System variables - Path - Edit
    echo   5. New - Add: C:\sox
    echo   6. OK - OK - OK
    echo.
    pause
    exit /b 1
)

echo OK: Added to PATH
echo.

echo.
echo ========================================
echo   Installation Complete!
echo ========================================
echo.
echo SoX has been installed to C:\sox
echo.
echo IMPORTANT: Please restart your terminal
echo.
echo To verify installation, open a NEW terminal and run:
echo   sox --version
echo.
pause
