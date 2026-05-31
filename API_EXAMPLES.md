# Qwen3-TTS HTTP API 示例

本项目提供一个本地 FastAPI 服务，方便工作流应用或其他客户端通过 HTTP 调用 Qwen3-TTS。

## 启动

```powershell
conda activate qwen3-tts
python api_server.py
```

默认地址：

- 服务：http://localhost:8080
- Swagger：http://localhost:8080/docs
- 健康检查：http://localhost:8080/health

可选环境变量：

```env
QWEN_TTS_HOST=0.0.0.0
QWEN_TTS_PORT=8080
QWEN_TTS_SKIP_STARTUP_LOAD=0
QWEN_TTS_MODEL_PATH=E:\App\Qwen3-TTS\models\Qwen3-TTS-12Hz-1.7B-CustomVoice
QWEN_TTS_CLONE_MODEL_PATH=E:\App\Qwen3-TTS\models\Qwen3-TTS-12Hz-1.7B-Base
```

`api_server.py` 会自动读取项目根目录下的 `.env`，且不会覆盖已经在系统环境变量中设置的值。

开发或自检时可临时设置 `QWEN_TTS_SKIP_STARTUP_LOAD=1`，服务会跳过启动加载，第一次真实 TTS 请求时再加载模型。

## 端点

### `GET /health`

用于脚本和 UI 检查服务是否在线，不会强制加载模型。

```json
{
  "status": "ok",
  "device": "cuda:0",
  "dtype": "bfloat16",
  "cuda_available": true,
  "model_loaded": true,
  "model_kind": "custom",
  "models": {
    "custom": "E:\\App\\Qwen3-TTS\\models\\Qwen3-TTS-12Hz-1.7B-CustomVoice",
    "clone": "E:\\App\\Qwen3-TTS\\models\\Qwen3-TTS-12Hz-1.7B-Base"
  }
}
```

### `POST /tts`

内置音色文本转语音。

```json
{
  "text": "你好，这是一段测试语音。",
  "language": "Chinese",
  "speaker": "Vivian",
  "instruct": "平稳、自然、清晰。"
}
```

返回：

```json
{
  "audio": "<base64 wav>",
  "sample_rate": 24000,
  "format": "wav"
}
```

### `POST /voice-design`

根据声音描述生成语音。

```json
{
  "text": "欢迎来到今天的节目。",
  "language": "Chinese",
  "instruct": "一位温暖、沉稳的纪录片旁白。"
}
```

### `POST /voice-clone`

根据参考音频克隆音色。`ref_audio` 可以是本地路径、URL 或模型支持的 base64 输入。

```json
{
  "text": "这是一段克隆音色测试。",
  "language": "Chinese",
  "ref_audio": "E:\\voices\\reference.wav",
  "ref_text": "参考音频里实际说出的文本。",
  "x_vector_only_mode": false
}
```

### `GET /speakers` 和 `GET /languages`

返回模型支持的内置说话人和语言。它们会按需加载 CustomVoice 模型。

## Python 调用示例

```python
import base64
import requests

payload = {
    "text": "你好，世界。",
    "language": "Chinese",
    "speaker": "Vivian",
    "instruct": "自然、清晰。",
}

response = requests.post("http://localhost:8080/tts", json=payload, timeout=1800)
response.raise_for_status()
data = response.json()

with open("output.wav", "wb") as f:
    f.write(base64.b64decode(data["audio"]))
```
