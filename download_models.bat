@echo off
chcp 65001 >nul
echo ========================================
echo   Qwen3-TTS 模型下载器
echo ========================================
echo.

echo 请选择下载方式:
echo.
echo [1] ModelScope (国内推荐，速度快)
echo [2] Hugging Face (国际)
echo.

set /p method="请输入选项 (1-2): "

if "%method%"=="1" (
    echo.
    echo 🚀 使用 ModelScope 下载...
    call conda activate qwen3-tts
    pip install -U modelscope
    
    echo.
    echo 正在下载 Tokenizer...
    modelscope download --model Qwen/Qwen3-TTS-Tokenizer-12Hz --local_dir ./models/Qwen3-TTS-Tokenizer-12Hz
    
    echo.
    echo 正在下载 CustomVoice 1.7B...
    modelscope download --model Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice --local_dir ./models/Qwen3-TTS-12Hz-1.7B-CustomVoice
    
    echo.
    set /p download_more="是否下载其他模型? (y/n): "
    if /i "%download_more%"=="y" (
        echo.
        echo 正在下载 VoiceDesign 1.7B...
        modelscope download --model Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign --local_dir ./models/Qwen3-TTS-12Hz-1.7B-VoiceDesign
        
        echo.
        echo 正在下载 Base 1.7B...
        modelscope download --model Qwen/Qwen3-TTS-12Hz-1.7B-Base --local_dir ./models/Qwen3-TTS-12Hz-1.7B-Base
    )
)

if "%method%"=="2" (
    echo.
    echo 🚀 使用 Hugging Face 下载...
    call conda activate qwen3-tts
    pip install -U "huggingface_hub[cli]"
    
    echo.
    echo 正在下载 Tokenizer...
    huggingface-cli download Qwen/Qwen3-TTS-Tokenizer-12Hz --local-dir ./models/Qwen3-TTS-Tokenizer-12Hz
    
    echo.
    echo 正在下载 CustomVoice 1.7B...
    huggingface-cli download Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice --local-dir ./models/Qwen3-TTS-12Hz-1.7B-CustomVoice
    
    echo.
    set /p download_more="是否下载其他模型? (y/n): "
    if /i "%download_more%"=="y" (
        echo.
        echo 正在下载 VoiceDesign 1.7B...
        huggingface-cli download Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign --local-dir ./models/Qwen3-TTS-12Hz-1.7B-VoiceDesign
        
        echo.
        echo 正在下载 Base 1.7B...
        huggingface-cli download Qwen/Qwen3-TTS-12Hz-1.7B-Base --local-dir ./models/Qwen3-TTS-12Hz-1.7B-Base
    )
)

if not "%method%"=="1" if not "%method%"=="2" (
    echo ❌ 无效的选项
    pause
    exit /b 1
)

echo.
echo ========================================
echo   🎉 下载完成！
echo ========================================
echo.
echo 模型已保存到 ./models/ 目录
echo 现在可以运行 start_webui.bat 启动 Web UI
echo.
pause
