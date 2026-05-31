@echo off
setlocal enabledelayedexpansion
chcp 65001 >nul
title Fix Dependencies

echo ========================================
echo   Qwen3-TTS - Fix Missing Dependencies
echo ========================================
echo.

echo Activating qwen3-tts environment...
call conda activate qwen3-tts
if errorlevel 1 (
    echo ERROR: Failed to activate environment
    pause
    exit /b 1
)

echo OK: Environment activated
echo.

echo Installing missing dependencies...
echo.

echo [1/3] Installing pytz...
pip install pytz
echo.

echo [2/3] Installing gradio...
pip install gradio
echo.

echo [3/4] Installing soundfile...
pip install soundfile
echo.

echo [4/4] Installing modelscope (for model downloading)...
pip install modelscope -i https://pypi.tuna.tsinghua.edu.cn/simple
echo.

echo ========================================
echo   Dependencies Fixed!
echo ========================================
echo.
echo You can now run start_webui.bat
echo.
pause
