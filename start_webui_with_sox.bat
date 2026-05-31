@echo off
setlocal enabledelayedexpansion
chcp 65001 >nul
title Qwen3-TTS Web UI (with SoX)

set NO_PROXY=localhost,127.0.0.1,0.0.0.0
set HF_ENDPOINT=https://hf-mirror.com

REM Detect local IP address
set LOCAL_IP=127.0.0.1
for /f "tokens=4" %%a in ('route print ^| findstr 0.0.0.0 ^| findstr /v "255.255.255.255"') do (
    set LOCAL_IP=%%a
)

echo ========================================
echo   Qwen3-TTS Web UI Launcher (with SoX)
echo ========================================
echo.

REM 添加 SoX 到 PATH
set "PATH=%PATH%;C:\Program Files (x86)\sox-14-4-2"

REM 验证 SoX 是否可用
echo Checking SoX installation...
sox --version >nul 2>&1
if errorlevel 1 (
    echo WARNING: SoX not found at C:\Program Files (x86)\sox-14-4-2
    echo The application will still work, but some audio features may be limited.
    echo.
) else (
    echo ✓ SoX found and ready to use
    echo.
)

echo Please select a model:
echo.
echo [1] CustomVoice 1.7B - Custom Voice (Recommended)
echo [2] CustomVoice 0.6B - Custom Voice (Small)
echo [3] VoiceDesign 1.7B - Voice Design
echo [4] Base 1.7B - Voice Clone
echo [5] Base 0.6B - Voice Clone (Small)
echo.

set /p "choice=Enter option (1-5): "

if "%choice%"=="1" (
    set MODEL=Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice
    set MODEL_NAME=CustomVoice 1.7B
)
if "%choice%"=="2" (
    set MODEL=Qwen/Qwen3-TTS-12Hz-0.6B-CustomVoice
    set MODEL_NAME=CustomVoice 0.6B
)
if "%choice%"=="3" (
    set MODEL=Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign
    set MODEL_NAME=VoiceDesign 1.7B
)
if "%choice%"=="4" (
    set MODEL=Qwen/Qwen3-TTS-12Hz-1.7B-Base
    set MODEL_NAME=Base 1.7B
)
if "%choice%"=="5" (
    set MODEL=Qwen/Qwen3-TTS-12Hz-0.6B-Base
    set MODEL_NAME=Base 0.6B
)

if not defined MODEL (
    echo ERROR: Invalid option
    pause
    exit /b 1
)

echo.
echo Select device:
echo [1] GPU (CUDA) - Recommended if available
echo [2] CPU - Slower but more compatible
echo.
set /p "device_choice=Enter option (1-2, default 1): "

if "%device_choice%"=="2" (
    set DEVICE=cpu
    set DEVICE_NAME=CPU
) else (
    set DEVICE=cuda
    set DEVICE_NAME=GPU
)

echo.
echo Starting %MODEL_NAME% model on %DEVICE_NAME% with SoX support...
echo 📍 本机访问: http://localhost:8000
echo 🌐 局域网访问: http://%LOCAL_IP%:8000
echo.
echo ⚠️ 注意: 如果其他电脑无法访问，请检查防火墙是否允许 8000 端口。
echo.
echo Tips: First launch will download model files, please wait...
echo.

call conda activate qwen3-tts
if errorlevel 1 (
    echo ERROR: Failed to activate environment
    echo Please run install.bat first
    pause
    exit /b 1
)

REM Start with SoX support, without FlashAttention
qwen-tts-demo %MODEL% --ip 0.0.0.0 --port 8000 --no-flash-attn --device %DEVICE%

pause
