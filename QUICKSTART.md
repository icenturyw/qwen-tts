# Qwen3-TTS 快速开始

这是一个本地 Qwen3-TTS 语音生成项目，当前提供三种使用方式：

- 原始 Web UI：快速体验模型能力。
- 本地 HTTP API：给其他程序调用 `/tts`、`/voice-design`、`/voice-clone`。
- 文章转口播工作流：从文章生成分镜、图片、语音和竖屏视频。

## 1. 安装环境

推荐使用独立 Conda 环境：

```powershell
conda create -n qwen3-tts python=3.12 -y
conda activate qwen3-tts
pip install -r requirements.txt
```

也可以使用项目元数据安装可选依赖：

```powershell
pip install -e ".[workflow]"
```

## 2. 检查环境

推荐先跑统一轻量检查：

```powershell
python dev_check.py
```

Windows 用户也可以双击：

```text
diagnose.bat
```

这也是 GitHub Actions 里 `dev-check` 工作流使用的本地检查入口；CI 默认运行 `python dev_check.py --skip-env`，不会下载模型或占用显存。

轻量检查不会加载模型：

```powershell
python test_installation.py
```

如果想验证模型加载和真实语音生成：

```powershell
python test_installation.py --with-model
```

## 3. 启动本地 API

```powershell
start_api_server.bat
```

`start_api_server.bat` 会优先调用 `qwen-tts-api`，如果命令入口不存在则回退到 `python api_server.py`。安装为可编辑包后也可以直接使用：

```powershell
qwen-tts-api
```

默认地址：

- API：http://localhost:8080
- 文档：http://localhost:8080/docs
- 健康检查：http://localhost:8080/health

开发诊断时可跳过启动加载模型：

```powershell
$env:QWEN_TTS_SKIP_STARTUP_LOAD="1"
python api_server.py
```

检查 API：

```powershell
python test_api_client.py
```

真实生成一段测试音频：

```powershell
python test_api_client.py --run-tts --output test_api_output.wav
```

## 4. 启动文章转视频工作流

先复制 `.env.example` 为 `.env`，填写 `CHATGPT2API_API_KEY`。本地 API 和工作流都会读取这个文件，系统环境变量优先级更高。

然后运行：

```powershell
start_workflow_app.bat
```

`start_workflow_app.bat` 会优先调用 `qwen-tts-workflow`，如果命令入口不存在则回退到 `python workflow_app.py`。也可以直接使用：

```powershell
qwen-tts-workflow
```

打开：

```text
http://localhost:7860
```

工作流会调用本地 Qwen3-TTS API 生成语音，并调用你配置的 OpenAI-compatible 文生文/文生图接口生成分镜和图片。

## 5. 启动原始 Web UI

```powershell
start_webui.bat
```

或手动运行：

```powershell
qwen-tts-demo Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice --ip 0.0.0.0 --port 8000
```

## 6. 运行 Python 示例

这些命令会加载模型并生成音频，首次运行可能需要下载权重：

```powershell
python example_custom_voice.py --output outputs/examples/custom_voice.wav
python example_voice_design.py --output outputs/examples/voice_design.wav
```

克隆音色需要准备参考音频：

```powershell
python example_voice_clone.py `
  --ref-audio E:\voices\reference.wav `
  --ref-text "参考音频中真实说出的文本" `
  --output outputs/examples/voice_clone.wav
```

只想跑一次最小模型冒烟测试：

```powershell
python quick_test.py
```

## 常用文件

- [api_server.py](api_server.py)：本地 FastAPI 服务。
- [workflow_app.py](workflow_app.py)：文章转口播分镜自动成片页面。
- [WORKFLOW_APP.md](WORKFLOW_APP.md)：工作流详细说明。
- [API_EXAMPLES.md](API_EXAMPLES.md)：HTTP API 示例。
- [test_installation.py](test_installation.py)：环境检查。
- [test_api_client.py](test_api_client.py)：运行中 API 检查客户端。
- [test_api_server_light.py](test_api_server_light.py)：不加载模型的 API 单元测试。
- [test_workflow_utils.py](test_workflow_utils.py)：工作流纯函数和 manifest 轻量单元测试。
- [dev_check.py](dev_check.py)：统一轻量开发检查入口。

## 命令行入口

`pip install -e ".[workflow]"` 后可用：

```powershell
qwen-tts-api
qwen-tts-workflow
qwen-tts-check
qwen-tts-api-check
qwen-tts-env-check
```
