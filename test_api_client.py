"""Small command-line client for checking a running Qwen3-TTS API server."""

from __future__ import annotations

import argparse
import base64
from pathlib import Path
from typing import Any

import requests


DEFAULT_BASE_URL = "http://localhost:8080"


def print_section(title: str) -> None:
    print("\n" + "=" * 60)
    print(title)
    print("=" * 60)


def request_json(method: str, url: str, **kwargs: Any) -> dict[str, Any]:
    response = requests.request(method, url, **kwargs)
    response.raise_for_status()
    return response.json()


def check_health(base_url: str) -> bool:
    print_section("Health")
    data = request_json("GET", f"{base_url}/health", timeout=10)
    print(f"status:        {data.get('status')}")
    print(f"device:        {data.get('device')}")
    print(f"dtype:         {data.get('dtype')}")
    print(f"cuda:          {data.get('cuda_available')}")
    print(f"model_loaded:  {data.get('model_loaded')}")
    print(f"model_kind:    {data.get('model_kind')}")
    return data.get("status") == "ok"


def check_index(base_url: str) -> bool:
    print_section("Index")
    data = request_json("GET", f"{base_url}/", timeout=10)
    print(f"name:     {data.get('name')}")
    print(f"version:  {data.get('version')}")
    for endpoint, description in data.get("endpoints", {}).items():
        print(f"- {endpoint}: {description}")
    return bool(data.get("name"))


def generate_tts(base_url: str, output: Path) -> bool:
    print_section("Generate /tts")
    payload = {
        "text": "你好，这是一段 Qwen3-TTS API 测试语音。",
        "language": "Chinese",
        "speaker": "Vivian",
        "instruct": "自然、清晰、平稳。",
    }
    data = request_json("POST", f"{base_url}/tts", json=payload, timeout=1800)
    audio = data.get("audio")
    if not audio:
        raise RuntimeError("Response did not include an audio field.")
    output.write_bytes(base64.b64decode(audio))
    print(f"wrote:       {output}")
    print(f"sample_rate: {data.get('sample_rate')}")
    print(f"format:      {data.get('format')}")
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL, help="API base URL")
    parser.add_argument("--run-tts", action="store_true", help="also call /tts and write a wav file")
    parser.add_argument("--output", default="test_api_output.wav", help="output wav path for --run-tts")
    args = parser.parse_args()

    base_url = args.base_url.rstrip("/")
    checks = [check_index(base_url), check_health(base_url)]
    if args.run_tts:
        checks.append(generate_tts(base_url, Path(args.output)))
    return 0 if all(checks) else 1


if __name__ == "__main__":
    raise SystemExit(main())
