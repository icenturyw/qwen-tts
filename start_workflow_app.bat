@echo off
setlocal enabledelayedexpansion
chcp 65001 >nul

set NO_PROXY=localhost,127.0.0.1,0.0.0.0
set PYTHONIOENCODING=utf-8
set PYTHONUTF8=1

if "%WORKFLOW_HOST%"=="" set WORKFLOW_HOST=0.0.0.0
if "%WORKFLOW_PORT%"=="" set WORKFLOW_PORT=7860

echo ========================================
echo   Article Video Workflow
echo ========================================
echo.
echo Local UI: http://localhost:%WORKFLOW_PORT%
echo Bind:     %WORKFLOW_HOST%:%WORKFLOW_PORT%
echo.
echo Tip: copy .env.example to .env and set CHATGPT2API_API_KEY before generating scripts/images.
echo.

call conda activate qwen3-tts
if errorlevel 1 (
    echo Failed to activate conda environment qwen3-tts.
    pause
    exit /b 1
)

qwen-tts-workflow
if errorlevel 9009 (
    echo qwen-tts-workflow command was not found. Falling back to python workflow_app.py.
    python workflow_app.py
)
set EXIT_CODE=%ERRORLEVEL%

echo.
echo Workflow app exited with code %EXIT_CODE%.
pause
exit /b %EXIT_CODE%
