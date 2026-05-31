@echo off
setlocal enabledelayedexpansion
chcp 65001 >nul
title Reinstall PyTorch with CUDA

echo ========================================
echo   Reinstall PyTorch with CUDA Support
echo ========================================
echo.
echo Your CUDA version: 13.1
echo We will install PyTorch with CUDA 12.1 support
echo (CUDA 12.1 is compatible with CUDA 13.1)
echo.

echo Activating environment...
call conda activate qwen3-tts
if errorlevel 1 (
    echo ERROR: Failed to activate environment
    pause
    exit /b 1
)

echo.
echo Step 1: Uninstalling current PyTorch...
pip uninstall torch torchvision torchaudio -y

echo.
echo Step 2: Installing PyTorch with CUDA 12.1...
echo This may take 5-10 minutes, please wait...
echo.

pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu121

if errorlevel 1 (
    echo.
    echo ERROR: Installation failed
    echo.
    echo Please try manually:
    echo   conda activate qwen3-tts
    echo   pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu121
    echo.
    pause
    exit /b 1
)

echo.
echo Step 3: Verifying installation...
python -c "import torch; print('PyTorch version:', torch.__version__); print('CUDA available:', torch.cuda.is_available()); print('CUDA version:', torch.version.cuda if torch.cuda.is_available() else 'N/A')"

if errorlevel 1 (
    echo.
    echo WARNING: Verification failed
) else (
    echo.
    echo ========================================
    echo   Installation Successful!
    echo ========================================
    echo.
    echo PyTorch with CUDA support is now installed
    echo You can now use GPU mode
    echo.
    echo Next step: Run start_webui.bat
    echo.
)

pause
