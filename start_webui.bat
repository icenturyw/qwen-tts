@echo off
setlocal enabledelayedexpansion
chcp 65001 >nul
title Qwen3-TTS Web UI v2

set NO_PROXY=localhost,127.0.0.1,0.0.0.0
set HF_ENDPOINT=https://hf-mirror.com

REM Detect local IP address
set LOCAL_IP=127.0.0.1
for /f "tokens=4" %%a in ('route print ^| findstr 0.0.0.0 ^| findstr /v "255.255.255.255"') do (
    set LOCAL_IP=%%a
)

echo ========================================
echo   Qwen3-TTS Web UI Launcher v2
echo ========================================
echo.
echo 🚀 正在启动 Web UI...
echo 📍 模型选择和设备设置已移至浏览器界面进行，更加灵活。
echo.
echo 📍 本机访问: http://localhost:8000
echo 🌐 局域网访问: http://%LOCAL_IP%:8000
echo.
echo 提示: 首次在 Web UI 中切换模型时可能需要下载，请耐心等待。
echo.

call conda activate qwen3-tts
if errorlevel 1 (
    echo ERROR: 无法激活环境 qwen3-tts
    echo 请先运行 install.bat 完成环境安装。
    pause
    exit /b 1
)

python webui_v2.py

pause
