@echo off
chcp 65001 >nul
title Qwen3-TTS 简易安装

echo ========================================
echo   Qwen3-TTS 简易安装脚本
echo ========================================
echo.
echo 💡 这是简化版安装脚本，适合遇到问题时使用
echo.
pause

echo.
echo 步骤 1: 检查 Conda
echo ----------------------------------------
where conda
if errorlevel 1 (
    echo.
    echo ❌ 未找到 Conda
    echo 请先安装 Anaconda 或 Miniconda
    echo.
    pause
    exit /b 1
)

echo.
echo 步骤 2: 显示 Conda 信息
echo ----------------------------------------
conda --version
conda info

echo.
echo 步骤 3: 创建环境
echo ----------------------------------------
echo 即将创建 Python 3.12 环境...
pause

conda create -n qwen3-tts python=3.12 -y
if errorlevel 1 (
    echo.
    echo ❌ 创建失败
    pause
    exit /b 1
)

echo.
echo 步骤 4: 激活环境
echo ----------------------------------------
call conda activate qwen3-tts
if errorlevel 1 (
    echo.
    echo ❌ 激活失败
    echo.
    echo 请尝试手动执行:
    echo   conda activate qwen3-tts
    echo   pip install qwen-tts
    echo.
    pause
    exit /b 1
)

echo.
echo 步骤 5: 显示 Python 信息
echo ----------------------------------------
python --version
pip --version

echo.
echo 步骤 6: 安装 qwen-tts
echo ----------------------------------------
echo 即将安装 qwen-tts 包...
pause

pip install -U qwen-tts
if errorlevel 1 (
    echo.
    echo ❌ 安装失败
    echo.
    echo 请尝试使用国内镜像:
    echo   pip install -U qwen-tts -i https://pypi.tuna.tsinghua.edu.cn/simple
    echo.
    pause
    exit /b 1
)

echo.
echo ========================================
echo   ✅ 安装完成！
echo ========================================
echo.
echo 下一步:
echo   1. 关闭此窗口
echo   2. 运行 start_webui.bat
echo.
pause
