@echo off
setlocal enabledelayedexpansion
chcp 65001 >nul
title Qwen3-TTS Complete Install

echo ========================================
echo   Qwen3-TTS Complete Installation
echo ========================================
echo.
echo This script will install ALL dependencies
echo.

echo Activating qwen3-tts environment...
call conda activate qwen3-tts
if errorlevel 1 (
    echo ERROR: Environment qwen3-tts not found
    echo Please run install.bat first to create the environment
    pause
    exit /b 1
)

echo OK: Environment activated
echo.

echo Installing all required packages...
echo This may take several minutes, please wait...
echo.

echo [1/5] Installing core package: qwen-tts
pip install -U qwen-tts
if errorlevel 1 (
    echo WARNING: Failed with default source, trying China mirror...
    pip install -U qwen-tts -i https://pypi.tuna.tsinghua.edu.cn/simple
)
echo.

echo [2/5] Installing Web UI dependencies
pip install -U gradio pytz
echo.

echo [3/5] Installing audio processing
pip install -U soundfile
echo.

echo [4/5] Installing model tools
pip install -U modelscope
echo.

echo [5/5] Verifying installation
python -c "import qwen_tts; import gradio; import soundfile; import pytz; print('All packages installed successfully!')"
if errorlevel 1 (
    echo.
    echo WARNING: Some packages may not be installed correctly
    echo Please check the error messages above
    echo.
) else (
    echo.
    echo ========================================
    echo   Installation Complete!
    echo ========================================
    echo.
    echo All dependencies are installed and verified
    echo.
    echo Next steps:
    echo   1. Close this window
    echo   2. Run start_webui.bat to launch Web UI
    echo   3. Or run example scripts
    echo.
)

pause
