# Qwen3-TTS 项目结构

## 核心代码

```text
qwen_tts/                         Python 包源码
qwen_tts/cli/demo.py              官方 Gradio demo 入口
qwen_tts/inference/               模型推理封装
qwen_tts/core/                    tokenizer 和底层模型组件
finetuning/                       微调相关脚本
examples/                         官方模型示例
```

## 本地应用扩展

```text
api_server.py                     本地 HTTP API 服务
workflow_app.py                   文章转口播分镜自动成片应用
webui_v2.py                       本地扩展 Web UI
check_workflow_app.py             工作流依赖和服务健康检查
test_api_client.py                运行中 API 检查客户端
test_api_server_light.py          不加载模型的 API 单元测试
test_workflow_utils.py            工作流纯函数和 manifest 轻量单元测试
dev_check.py                      统一轻量开发检查入口
```

## 启动脚本

```text
start_api_server.bat              启动 FastAPI 服务，默认 8080 端口
start_workflow_app.bat            启动文章转视频工作流，默认 7860 端口
start_webui.bat                   启动原始 Web UI
download_models.bat               下载模型权重
diagnose.bat                      诊断环境
```

`start_api_server.bat` 和 `start_workflow_app.bat` 会优先调用 `pyproject.toml` 中声明的命令行入口；如果尚未安装为可编辑包，会自动回退到对应的 `python *.py` 文件。

## 示例脚本

```text
example_custom_voice.py           内置音色生成示例，支持 --text/--speaker/--output
example_voice_design.py           自然语言声音设计示例，支持 --instruct/--output
example_voice_clone.py            音色克隆示例，要求显式传入 --ref-audio
quick_test.py                     调用 test_installation.py 的模型冒烟测试
test_simple.py                    兼容旧入口的最小 CustomVoice 示例
```

## 配置与文档

```text
.env.example                      工作流和 API 环境变量模板
requirements.txt                  本地应用推荐依赖
pyproject.toml                    Python 包元数据和 optional dependencies
.github/workflows/dev-check.yml   轻量 CI：编译、API 单测、工作流工具单测
QUICKSTART.md                     快速开始
API_EXAMPLES.md                   HTTP API 示例
WORKFLOW_APP.md                   自动成片工作流说明
```

## 运行时目录

这些目录由本地运行生成，默认不会提交到 Git：

```text
models/                           本地模型权重
outputs/                          工作流、音频、视频输出
previews/                         预览文件
*.log                             服务日志
*.wav / *.mp4 / *.srt             生成产物
```

## 推荐开发检查

轻量检查：

```powershell
python dev_check.py
```

CI 使用同一个入口的轻量模式：

```powershell
python dev_check.py --skip-env
```

只跑编译和轻量单测：

```powershell
python dev_check.py --skip-env
```

检查运行中的 API：

```powershell
python dev_check.py --with-api
```

真实调用 TTS：

```powershell
python test_api_client.py --run-tts --output test_api_output.wav
```

## 使用路径选择

| 方式 | 适合场景 | 入口 |
| --- | --- | --- |
| 原始 Web UI | 快速试听、手工体验模型 | `start_webui.bat` |
| HTTP API | 接入其他程序、批处理、远程调用 | `start_api_server.bat` |
| 文章转视频工作流 | 从文章自动生成口播短视频 | `start_workflow_app.bat` |
| Python 示例 | 学习模型调用方式 | `example_*.py` |

## 命令行入口

`pyproject.toml` 提供以下 console scripts：

```text
qwen-tts-demo                     官方 Gradio demo
qwen-tts-api                      本地 FastAPI 服务
qwen-tts-workflow                 文章转视频工作流
qwen-tts-check                    统一轻量开发检查
qwen-tts-api-check                运行中 API 检查客户端
qwen-tts-env-check                环境检查
```

## 维护原则

- 真实模型推理测试放在显式命令后面，例如 `--with-model` 或 `--run-tts`。
- 常规单元测试保持轻量，不应默认下载模型或占用显存。
- 输出目录、模型目录和日志文件保持忽略，避免把本地产物混进提交。
- API 和工作流配置优先通过 `.env` 或环境变量设置。
- 项目声明支持 Python 3.9；使用 `str | None` 等现代注解时，入口文件需要启用 `from __future__ import annotations`。
