import shutil
import sys

import requests

import workflow_app as app


def check(name: str, ok: bool, detail: str = "") -> bool:
    mark = "OK" if ok else "FAIL"
    print(f"[{mark}] {name}{': ' + detail if detail else ''}")
    return ok


def main() -> int:
    config = app.get_config()
    results = []
    has_api_key = bool(config.api_key)
    results.append(check("API key", has_api_key, "CHATGPT2API_API_KEY configured" if has_api_key else "missing"))
    results.append(check("ffmpeg", bool(shutil.which("ffmpeg") and shutil.which("ffprobe"))))

    if has_api_key:
        try:
            response = requests.get(f"{config.llm_base_url}/models", headers={"Authorization": f"Bearer {config.api_key}"}, timeout=10)
            results.append(check("chatgpt2api", response.ok, f"HTTP {response.status_code}"))
        except Exception as exc:
            results.append(check("chatgpt2api", False, str(exc)))
    else:
        results.append(check("chatgpt2api", False, "skipped because CHATGPT2API_API_KEY is missing"))

    try:
        response = requests.get(f"{config.tts_base_url}/health", timeout=15)
        detail = f"HTTP {response.status_code}"
        if response.ok:
            data = response.json()
            detail += f", device={data.get('device')}, loaded={data.get('model_loaded')}"
        results.append(check("Qwen3-TTS API", response.ok, detail))
    except Exception as exc:
        results.append(check("Qwen3-TTS API", False, str(exc)))

    try:
        app.create_ui()
        results.append(check("Gradio app", True))
    except Exception as exc:
        results.append(check("Gradio app", False, str(exc)))

    return 0 if all(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
