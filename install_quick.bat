@echo off
setlocal enabledelayedexpansion
chcp 65001 >nul
title Qwen3-TTS Quick Install

echo ========================================
echo   Qwen3-TTS Quick Install
echo ========================================
echo.
echo This script will install qwen-tts in existing environment
echo.

echo Activating qwen3-tts environment...
call conda activate qwen3-tts
if errorlevel 1 (
    echo ERROR: Failed to activate qwen3-tts environment
    echo.
    echo The environment may not exist. Please run install.bat first.
    echo.
    pause
    exit /b 1
)

echo OK: Environment activated
echo.

echo Checking Python version...
python --version
echo.

echo Installing qwen-tts...
echo This may take a few minutes, please wait...
echo.

pip install -U qwen-tts
if errorlevel 1 (
    echo.
    echo ERROR: Installation failed
    echo.
    echo Trying with China mirror...
    pip install -U qwen-tts -i https://pypi.tuna.tsinghua.edu.cn/simple
    if errorlevel 1 (
        echo.
        echo ERROR: Installation failed even with mirror
        echo Please check your network connection
        echo.
        pause
        exit /b 1
    )
)

echo.
echo ========================================
echo   Installation Complete!
echo ========================================
echo.
echo OK: qwen-tts has been installed
echo.
echo Next steps:
echo   1. Close this window
echo   2. Run start_webui.bat to launch Web UI
echo   3. Or run: python example_custom_voice.py
echo.
pause
