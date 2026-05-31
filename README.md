# Qwen3-TTS 本地工作流工具

这是一个基于 Qwen3-TTS 的本地语音合成与“文章转口播视频”工作流项目。项目保留了 Qwen3-TTS 的文本转语音、音色设计、声音克隆能力，并在此基础上扩展了一个面向内容生产的 Web 工作台：输入文章后生成口播文稿和分镜 JSON，再生成分镜图片、口播语音、字幕并合成竖屏视频。

## 工作流重点

工作流应用位于 [workflow_app.py](workflow_app.py)，默认通过 [start_workflow_app.bat](start_workflow_app.bat) 启动。

它把一篇文章拆成完整短视频生产流程：

1. 输入视频题目和文章正文。
2. 选择生图风格、说话人、整体语气和音色模式。
3. 生成可编辑的口播文稿与分镜 JSON。
4. 校验或手动调整分镜 JSON。
5. 分步生成图片、语音、字幕和最终视频，或一键自动成片。
6. 从历史项目继续处理，并支持导出项目 ZIP。

## 运行截图

### 工作流首页

![工作流首页](assets/readme/workflow-home.png)

### 音色与克隆配置

![音色与克隆配置](assets/readme/workflow-voice.png)

### 加载历史项目与分镜编辑

![历史项目与分镜编辑](assets/readme/workflow-editor-actions.png)

### 生成状态与最终视频区域

![生成状态与最终视频区域](assets/readme/workflow-result-status.png)

## 主要能力

- 文章转短视频：从长文或 Markdown 生成口播结构、分镜、字幕和竖屏视频。
- 可编辑分镜：中间产物以 JSON 保存，方便人工复核、重写提示词和继续生成。
- 本地 TTS API：通过 [api_server.py](api_server.py) 暴露 Qwen3-TTS 语音生成接口。
- 内置音色：支持 CustomVoice 模型的内置说话人。
- 克隆音色：支持上传参考音频并保存多个克隆音色版本。
- 历史项目：每次运行写入 `outputs/workflows/<run_id>/`，可继续加载、检查状态和导出。
- 开发检查：提供轻量自检、API 客户端测试和工作流依赖检查脚本。

## 快速启动

建议使用独立的 Python/Conda 环境。

```bat
conda create -n qwen3-tts python=3.12 -y
conda activate qwen3-tts
pip install -e ".[dev]"
```

复制环境变量模板：

```bat
copy .env.example .env
```

至少需要在 `.env` 中配置文本/图片模型接口密钥：

```env
CHATGPT2API_BASE_URL=http://your-openai-compatible-endpoint/v1
CHATGPT2API_API_KEY=sk-your-key-here
WORKFLOW_TEXT_MODEL=gpt-5-5
WORKFLOW_IMAGE_MODEL=gpt-image-2
```

启动本地 Qwen3-TTS API：

```bat
start_api_server.bat
```

启动文章转口播工作流页面：

```bat
start_workflow_app.bat
```

浏览器打开：

```text
http://localhost:7860
```

## 模型路径配置

本地模型默认从 `.env` 读取：

```env
QWEN_TTS_BASE_URL=http://localhost:8080
QWEN_TTS_MODEL_PATH=E:\App\Qwen3-TTS\models\Qwen3-TTS-12Hz-1.7B-CustomVoice
QWEN_TTS_CLONE_MODEL_PATH=E:\App\Qwen3-TTS\models\Qwen3-TTS-12Hz-1.7B-Base
WORKFLOW_DEFAULT_SPEAKER=Vivian
WORKFLOW_DEFAULT_TONE=平稳纪实
```

如果只想检查工作流页面和依赖，不想启动时加载大模型，可以临时设置：

```env
QWEN_TTS_SKIP_STARTUP_LOAD=1
```

## 输出结构

每个工作流项目会写入：

```text
outputs/workflows/<run_id>/
  script.json
  storyboard.json
  manifest.json
  images/scene_*.png
  audio/narration_full.wav
  subtitles.srt
  final.mp4
```

克隆音色保存位置：

```text
outputs/clone_voices/<profile_id>/
  profile.json
  reference.wav
```

## 常用入口

| 入口 | 作用 |
| --- | --- |
| [start_workflow_app.bat](start_workflow_app.bat) | 启动文章转口播视频工作流 |
| [start_api_server.bat](start_api_server.bat) | 启动本地 Qwen3-TTS FastAPI 服务 |
| [start_webui.bat](start_webui.bat) | 启动基础 WebUI 体验 |
| [dev_check.py](dev_check.py) | 运行轻量开发检查 |
| [check_workflow_app.py](check_workflow_app.py) | 检查工作流依赖、服务和页面 |
| [test_api_client.py](test_api_client.py) | 测试运行中的 TTS API |

## API 服务

启动：

```bat
start_api_server.bat
```

健康检查：

```text
http://localhost:8080/health
```

接口示例见 [API_EXAMPLES.md](API_EXAMPLES.md)。

## 开发检查

快速检查：

```bat
python dev_check.py --skip-env
```

检查工作流环境：

```bat
python check_workflow_app.py
```

真实调用 TTS：

```bat
python test_api_client.py --run-tts --output test_api_output.wav
```

## 说明

Qwen3-TTS 支持中文、英文、日文、韩文、德文、法文、俄文、葡萄牙文、西班牙文和意大利文等多语言语音生成能力。本项目的重点不是单纯复刻官方 Demo，而是把 Qwen3-TTS 封装为本地 API 和内容生产工作流，方便把文章、口播、分镜、配音和成片串成一个可复用的生产管线。

原始模型、论文和模型下载信息可参考 Qwen 官方项目：

- [Qwen3-TTS GitHub](https://github.com/QwenLM/Qwen3-TTS)
- [Qwen3-TTS Hugging Face](https://huggingface.co/collections/Qwen/qwen3-tts)
- [Qwen3-TTS ModelScope](https://modelscope.cn/collections/Qwen/Qwen3-TTS)

## License

本项目沿用原项目的 Apache-2.0 License，详见 [LICENSE](LICENSE)。
