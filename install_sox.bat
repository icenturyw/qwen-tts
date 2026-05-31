@echo off
setlocal enabledelayedexpansion
title Install SoX

echo ========================================
echo   SoX Installation Script
echo ========================================
echo.
echo SoX is an audio processing tool
echo Installing it will remove the SoX warning
echo.

REM Check if running as administrator
net session >nul 2>&1
if errorlevel 1 (
    echo ERROR: This script requires administrator privileges
    echo.
    echo Please:
    echo   1. Right-click this file
    echo   2. Select "Run as administrator"
    echo.
    pause
    exit /b 1
)

echo Checking if Chocolatey is installed...
where choco >nul 2>&1
if errorlevel 1 (
    echo.
    echo Chocolatey is not installed
    echo.
    echo Installing Chocolatey...
    echo This may take a few minutes...
    echo.
    
    powershell -NoProfile -ExecutionPolicy Bypass -Command "Set-ExecutionPolicy Bypass -Scope Process -Force; [System.Net.ServicePointManager]::SecurityProtocol = [System.Net.ServicePointManager]::SecurityProtocol -bor 3072; iex ((New-Object System.Net.WebClient).DownloadString('https://community.chocolatey.org/install.ps1'))"
    
    if errorlevel 1 (
        echo.
        echo ERROR: Failed to install Chocolatey
        echo.
        echo Please install manually:
        echo   1. Visit: https://chocolatey.org/install
        echo   2. Or download SoX from: https://sourceforge.net/projects/sox/
        echo.
        pause
        exit /b 1
    )
    
    echo OK: Chocolatey installed
    
    REM Refresh environment
    call refreshenv >nul 2>&1
)

echo OK: Chocolatey is installed
echo.

echo Installing SoX...
choco install sox -y

if errorlevel 1 (
    echo.
    echo ERROR: Failed to install SoX
    echo.
    echo Please try manual installation:
    echo   1. Download from: https://sourceforge.net/projects/sox/
    echo   2. Extract to C:\Program Files\sox
    echo   3. Add to PATH
    echo.
    pause
    exit /b 1
)

echo.
echo ========================================
echo   Installation Complete!
echo ========================================
echo.

echo Verifying installation...
sox --version
if errorlevel 1 (
    echo.
    echo WARNING: SoX command not found
    echo Please restart your terminal and try again
) else (
    echo.
    echo OK: SoX is installed and working!
)

echo.
echo Please restart your terminal for changes to take effect
echo.
pause
