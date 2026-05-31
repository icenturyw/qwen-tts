@echo off
setlocal enabledelayedexpansion
chcp 65001 >nul
title Qwen3-TTS Diagnostics

echo ========================================
echo   Qwen3-TTS Diagnostics
echo ========================================
echo.

echo [1/6] Conda
echo ----------------------------------------
where conda >nul 2>&1
if errorlevel 1 (
    echo [FAIL] Conda was not found on PATH.
) else (
    for /f "tokens=*" %%i in ('conda --version 2^>^&1') do echo [OK] %%i
)

echo.
echo [2/6] Python
echo ----------------------------------------
where python >nul 2>&1
if errorlevel 1 (
    echo [FAIL] Python was not found on PATH.
) else (
    python --version
    pip --version
)

echo.
echo [3/6] qwen3-tts Conda environment
echo ----------------------------------------
conda env list | findstr /C:"qwen3-tts" >nul 2>&1
if errorlevel 1 (
    echo [FAIL] Conda environment qwen3-tts does not exist.
    echo Run install.bat first, or create it manually.
) else (
    echo [OK] Conda environment qwen3-tts exists.
    call conda activate qwen3-tts
    if errorlevel 1 (
        echo [FAIL] Failed to activate qwen3-tts.
    ) else (
        echo [OK] Activated qwen3-tts.
        python --version
    )
)

echo.
echo [4/6] Project checks
echo ----------------------------------------
python dev_check.py --skip-env
if errorlevel 1 (
    echo [FAIL] Lightweight project checks failed.
) else (
    echo [OK] Lightweight project checks passed.
)

echo.
echo [5/6] External tools
echo ----------------------------------------
where ffmpeg >nul 2>&1
if errorlevel 1 (echo [FAIL] ffmpeg not found.) else (echo [OK] ffmpeg found.)
where ffprobe >nul 2>&1
if errorlevel 1 (echo [FAIL] ffprobe not found.) else (echo [OK] ffprobe found.)

echo.
echo [6/6] System summary
echo ----------------------------------------
systeminfo | findstr /B /C:"OS Name" /C:"OS Version" 2>nul
wmic path win32_VideoController get name 2>nul

echo.
echo ========================================
echo   Diagnostics Complete
echo ========================================
echo.
echo Optional: run python dev_check.py for full environment checks.
echo Optional: run python test_api_client.py after starting the API server.
echo.
pause
