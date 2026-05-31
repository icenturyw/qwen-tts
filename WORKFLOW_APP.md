# 文章转口播分镜自动成片工作流

`workflow_app.py` 把一篇文章拆成短视频生产流程：生成口播文稿和分镜 JSON，生成分镜图，调用本地 Qwen3-TTS 生成语音，再用 ffmpeg 合成竖屏视频。

## 启动

1. 启动本地 TTS API：

   ```bat
   start_api_server.bat
   ```

2. 启动工作流页面：

   ```bat
   start_workflow_app.bat
   ```

3. 打开：

   ```text
   http://localhost:7860
   ```

## 配置

复制 `.env.example` 为 `.env`，至少填写 `CHATGPT2API_API_KEY`。`api_server.py` 和 `workflow_app.py` 都会读取项目根目录下的 `.env`，且不会覆盖已经存在的系统环境变量。

```env
CHATGPT2API_BASE_URL=http://38.60.91.65/v1
CHATGPT2API_API_KEY=sk-your-key-here
WORKFLOW_TEXT_MODEL=gpt-5-5
WORKFLOW_IMAGE_MODEL=gpt-image-2

QWEN_TTS_BASE_URL=http://localhost:8080
QWEN_TTS_HOST=0.0.0.0
QWEN_TTS_PORT=8080
QWEN_TTS_SKIP_STARTUP_LOAD=0
QWEN_TTS_MODEL_PATH=E:\App\Qwen3-TTS\models\Qwen3-TTS-12Hz-1.7B-CustomVoice
QWEN_TTS_CLONE_MODEL_PATH=E:\App\Qwen3-TTS\models\Qwen3-TTS-12Hz-1.7B-Base

WORKFLOW_DEFAULT_SPEAKER=Vivian
WORKFLOW_DEFAULT_TONE=平稳纪实
WORKFLOW_TTS_TIMEOUT=1800
WORKFLOW_TTS_FALLBACK_TO_SCENES=1
WORKFLOW_TTS_FULL_TEXT_MAX_CHARS=2000
WORKFLOW_IMAGE_CONCURRENCY=3
WORKFLOW_IMAGE_RETRIES=3
WORKFLOW_IMAGE_TIMEOUT=200
```

`WORKFLOW_DEFAULT_SPEAKER` 必须是页面支持的内置说话人之一，例如 `Vivian`、`Sohee`、`Ryan`。`WORKFLOW_DEFAULT_TONE` 必须是页面支持的整体语气之一，例如 `平稳纪实`、`新闻播报`、`温暖讲述`。

## 标准流程

1. 输入题目和文章正文。
2. 选择生图风格、说话人、整体语气和音色模式。
3. 点击“生成口播文稿和分镜”，得到可编辑 JSON。
4. 修改 JSON 后点击“保存/校验分镜 JSON”。
5. 分步执行“生成图片”“生成语音”“合成视频”，或直接点击“一键生成图片、语音并自动成片”。
6. 使用“历史项目”继续处理旧项目，或导出项目 ZIP。

## 音色模式

- 内置音色：调用 `/tts`，使用 CustomVoice 模型和内置 speaker。
- 克隆音色：调用 `/voice-clone`，使用 Base 模型和参考音频。

克隆音色建议准备干净、无背景音乐的参考音频。默认 ICL 模式建议填写参考音频原文；勾选 `x-vector only` 后可以不填原文，但稳定性可能下降。

## 输出结构

每次新项目会写入：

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

试听缓存位于：

```text
outputs/workflows/_speaker_previews/
```

克隆音色配置位于：

```text
outputs/clone_voices/<profile_id>/
  profile.json
  reference.wav
```

## 健康检查

运行：

```bat
python check_workflow_app.py
```

日常开发也可以运行统一轻量检查：

```bat
python dev_check.py
```

它会检查：

- `.env` 密钥是否已配置
- `chatgpt2api /models` 是否可访问
- `Qwen3-TTS API /health` 是否在线
- `ffmpeg/ffprobe` 是否在 PATH 中
- Gradio 页面是否能正常初始化

也可以直接访问：

```text
http://localhost:8080/health
```

## 故障排查

如果语音生成卡住，先看 `api_stdout.log` 是否出现 `[TTS] start` 和 `[TTS] done`。只有 start 没有 done，通常说明模型仍在推理或请求超时。

可调整：

- `WORKFLOW_TTS_TIMEOUT`：提高 TTS 请求超时时间。
- `WORKFLOW_TTS_FULL_TEXT_MAX_CHARS`：超过该长度时按分镜生成语音。
- `WORKFLOW_TTS_FALLBACK_TO_SCENES=1`：整篇生成失败后自动回退到分镜语音。
- `QWEN_TTS_SKIP_STARTUP_LOAD=1`：开发自检时跳过 API 启动加载模型。
