@echo off
setlocal enabledelayedexpansion
chcp 65001 >nul
title Qwen3-TTS Install

echo ========================================
echo   Qwen3-TTS Environment Setup
echo ========================================
echo.
echo Tips: Please check error messages if any issues occur
echo.

REM Check current directory
echo Current directory: %CD%
echo.

echo [1/4] Checking Conda...
where conda >nul 2>&1
if errorlevel 1 (
    echo.
    echo ERROR: Conda not found
    echo.
    echo Please install one of the following:
    echo   - Anaconda: https://www.anaconda.com/download
    echo   - Miniconda: https://docs.conda.io/en/latest/miniconda.html
    echo.
    echo After installation, please restart your terminal
    echo.
    pause
    exit /b 1
)

REM Show conda version
for /f "tokens=*" %%i in ('conda --version 2^>^&1') do set CONDA_VER=%%i
echo OK: Conda installed: !CONDA_VER!

echo.
echo [2/4] Creating Python 3.12 environment (qwen3-tts)...
echo This may take a few minutes, please wait...
echo.

REM Check if environment exists
conda env list | findstr "qwen3-tts" >nul 2>&1
if not errorlevel 1 (
    echo WARNING: Environment qwen3-tts already exists
    set /p "RECREATE=Recreate environment? (y/n): "
    if /i "!RECREATE!"=="y" (
        echo Removing old environment...
        call conda deactivate 2>nul
        conda env remove -n qwen3-tts -y
        echo Creating new environment...
        conda create -n qwen3-tts python=3.12 -y
        if errorlevel 1 goto :create_failed
    ) else (
        echo Skipping environment creation, using existing one
        goto :skip_create
    )
) else (
    conda create -n qwen3-tts python=3.12 -y
    if errorlevel 1 goto :create_failed
)

:skip_create
echo OK: Environment ready

echo.
echo [3/4] Activating environment and installing qwen-tts...
echo.

REM Activate conda environment
call conda activate qwen3-tts
if errorlevel 1 (
    echo ERROR: Failed to activate environment
    echo Please try manually: conda activate qwen3-tts
    pause
    exit /b 1
)

echo OK: Environment activated
echo.
echo Installing qwen-tts...
echo This may take a few minutes, please wait...
echo.

pip install -U qwen-tts
if errorlevel 1 (
    echo.
    echo ERROR: Failed to install qwen-tts
    echo.
    echo Possible reasons:
    echo   1. Network connection issue
    echo   2. Outdated pip version
    echo.
    echo Please try:
    echo   1. Upgrade pip: python -m pip install --upgrade pip
    echo   2. Use mirror: pip install -U qwen-tts -i https://pypi.tuna.tsinghua.edu.cn/simple
    echo.
    pause
    exit /b 1
)
echo OK: qwen-tts installed successfully

echo.
echo Installing modelscope...
pip install modelscope -i https://pypi.tuna.tsinghua.edu.cn/simple
if errorlevel 1 (
    echo WARNING: Failed to install modelscope. You may need to install it manually.
) else (
    echo OK: modelscope installed successfully
)

echo.
echo [4/4] Install FlashAttention 2 (optional)...
echo.
echo WARNING: FlashAttention 2 requires compilation, may take long time
echo WARNING: Installation failure does not affect basic usage
echo.
set /p "INSTALL_FA=Install FlashAttention 2? (y/n, default n): "

if /i "!INSTALL_FA!"=="y" (
    echo.
    echo Installing FlashAttention 2...
    echo This may take 10-30 minutes, please wait...
    echo.
    pip install -U flash-attn --no-build-isolation
    if errorlevel 1 (
        echo.
        echo WARNING: FlashAttention 2 installation failed
        echo This does not affect basic usage, you can continue
        echo.
    ) else (
        echo OK: FlashAttention 2 installed successfully
    )
) else (
    echo Skipping FlashAttention 2 installation
    echo To install later, run: pip install -U flash-attn --no-build-isolation
)

echo.
echo ========================================
echo   Installation Complete!
echo ========================================
echo.
echo OK: Python environment: qwen3-tts (Python 3.12)
echo OK: Core package: qwen-tts
echo.
echo Next steps:
echo   1. Close this window
echo   2. Run start_webui.bat to launch Web UI
echo   3. Or run example scripts: python example_custom_voice.py
echo.
echo To activate environment: conda activate qwen3-tts
echo.
echo See documentation: README.md
echo.
pause
exit /b 0

:create_failed
echo.
echo ERROR: Failed to create environment
echo.
echo Possible reasons:
echo   1. Network connection issue
echo   2. Insufficient disk space
echo   3. Permission denied
echo.
echo Please try:
echo   1. Check network connection
echo   2. Run as administrator
echo   3. Clean conda cache: conda clean --all
echo.
pause
exit /b 1
