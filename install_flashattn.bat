@echo off
setlocal enabledelayedexpansion
title Install FlashAttention 2

echo ========================================
echo   FlashAttention 2 Installation Script
echo ========================================
echo.
echo WARNING: This installation is COMPLEX and TIME-CONSUMING
echo.
echo Requirements:
echo   - Visual Studio 2019/2022 with C++ tools
echo   - CUDA Toolkit 11.8 or 12.x
echo   - 16GB+ RAM
echo   - 30-60 minutes compilation time
echo.
echo Benefits:
echo   - 30-40%% less GPU memory usage
echo   - 10-20%% faster inference
echo.
echo Alternative:
echo   - Use 0.6B model (smaller, no compilation needed)
echo   - Current setup works fine without FlashAttention
echo.

set /p "CONTINUE=Do you want to continue? (y/n): "
if /i not "%CONTINUE%"=="y" (
    echo.
    echo Installation cancelled
    echo You can use Qwen3-TTS without FlashAttention
    pause
    exit /b 0
)

echo.
echo ========================================
echo   Checking Prerequisites
echo ========================================
echo.

echo [1/4] Checking CUDA...
nvidia-smi >nul 2>&1
if errorlevel 1 (
    echo ERROR: NVIDIA GPU not found or driver not installed
    echo FlashAttention 2 requires NVIDIA GPU
    pause
    exit /b 1
)

echo OK: NVIDIA GPU detected
nvidia-smi | findstr "CUDA Version"
echo.

echo [2/4] Checking Visual Studio...
where cl >nul 2>&1
if errorlevel 1 (
    echo WARNING: Visual Studio C++ compiler not found
    echo.
    echo Please install Visual Studio 2019 or 2022 with:
    echo   - Desktop development with C++
    echo   - Windows 10 SDK
    echo   - MSVC v142 or v143
    echo.
    echo Download: https://visualstudio.microsoft.com/downloads/
    echo.
    set /p "SKIP_VS=Continue anyway? (y/n): "
    if /i not "!SKIP_VS!"=="y" (
        pause
        exit /b 1
    )
) else (
    echo OK: Visual Studio C++ compiler found
    cl 2>&1 | findstr "Version"
)
echo.

echo [3/4] Checking CUDA Toolkit...
where nvcc >nul 2>&1
if errorlevel 1 (
    echo WARNING: CUDA Toolkit not found
    echo.
    echo Please install CUDA Toolkit:
    echo   - CUDA 11.8: https://developer.nvidia.com/cuda-11-8-0-download-archive
    echo   - CUDA 12.x: https://developer.nvidia.com/cuda-downloads
    echo.
    set /p "SKIP_CUDA=Continue anyway? (y/n): "
    if /i not "!SKIP_CUDA!"=="y" (
        pause
        exit /b 1
    )
) else (
    echo OK: CUDA Toolkit found
    nvcc --version | findstr "release"
)
echo.

echo [4/4] Activating conda environment...
call conda activate qwen3-tts
if errorlevel 1 (
    echo ERROR: Failed to activate qwen3-tts environment
    pause
    exit /b 1
)
echo OK: Environment activated
echo.

echo ========================================
echo   Installing FlashAttention 2
echo ========================================
echo.
echo This will take 30-60 minutes...
echo Please be patient and do not close this window
echo.
pause

echo Setting environment variables...
set MAX_JOBS=4
set TORCH_CUDA_ARCH_LIST=7.5;8.0;8.6;8.9;9.0
echo.

echo Starting installation...
echo.
pip install flash-attn --no-build-isolation

if errorlevel 1 (
    echo.
    echo ========================================
    echo   Installation Failed
    echo ========================================
    echo.
    echo Common issues:
    echo   1. Missing Visual Studio C++ tools
    echo   2. Missing CUDA Toolkit
    echo   3. Incompatible CUDA version
    echo   4. Insufficient memory
    echo.
    echo You can still use Qwen3-TTS without FlashAttention
    echo Just use the default settings
    echo.
    pause
    exit /b 1
)

echo.
echo ========================================
echo   Verifying Installation
echo ========================================
echo.

python -c "import flash_attn; print('FlashAttention 2 version:', flash_attn.__version__)"
if errorlevel 1 (
    echo.
    echo WARNING: Installation completed but verification failed
    echo.
) else (
    echo.
    echo ========================================
    echo   Installation Successful!
    echo ========================================
    echo.
    echo FlashAttention 2 is now installed
    echo.
    echo To use it, modify start_webui.bat:
    echo   Remove: --no-flash-attn
    echo.
    echo Or in Python code:
    echo   attn_implementation="flash_attention_2"
    echo.
)

pause
