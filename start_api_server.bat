@echo off
setlocal enabledelayedexpansion
chcp 65001 >nul

set NO_PROXY=localhost,127.0.0.1,0.0.0.0
set PYTHONIOENCODING=utf-8
set PYTHONUTF8=1

if "%QWEN_TTS_HOST%"=="" set QWEN_TTS_HOST=0.0.0.0
if "%QWEN_TTS_PORT%"=="" set QWEN_TTS_PORT=8080

set LOCAL_IP=127.0.0.1
for /f "tokens=4" %%a in ('route print ^| findstr 0.0.0.0 ^| findstr /v "255.255.255.255"') do (
    set LOCAL_IP=%%a
)

echo ========================================
echo   Qwen3-TTS API Server
echo ========================================
echo.
echo Local:   http://localhost:%QWEN_TTS_PORT%
echo LAN:     http://%LOCAL_IP%:%QWEN_TTS_PORT%
echo Docs:    http://localhost:%QWEN_TTS_PORT%/docs
echo Health:  http://localhost:%QWEN_TTS_PORT%/health
echo.
echo Tip: set QWEN_TTS_SKIP_STARTUP_LOAD=1 to start quickly for diagnostics.
echo.

call conda activate qwen3-tts
if errorlevel 1 (
    echo Failed to activate conda environment qwen3-tts.
    pause
    exit /b 1
)

qwen-tts-api
if errorlevel 9009 (
    echo qwen-tts-api command was not found. Falling back to python api_server.py.
    python api_server.py
)
set EXIT_CODE=%ERRORLEVEL%

echo.
echo API server exited with code %EXIT_CODE%.
pause
exit /b %EXIT_CODE%
