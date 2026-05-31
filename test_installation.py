"""Environment checker for the local Qwen3-TTS project."""

from __future__ import annotations

import argparse
import importlib
import shutil
import sys
from typing import Iterable


CORE_PACKAGES = {
    "torch": "PyTorch",
    "soundfile": "SoundFile",
    "qwen_tts": "Qwen-TTS",
}

API_PACKAGES = {
    "fastapi": "FastAPI",
    "uvicorn": "Uvicorn",
    "requests": "Requests",
}

WORKFLOW_PACKAGES = {
    "gradio": "Gradio",
    "PIL": "Pillow",
}


def check_imports(packages: dict[str, str]) -> list[str]:
    missing: list[str] = []
    for module_name, display_name in packages.items():
        try:
            importlib.import_module(module_name)
            print(f"[OK]   {display_name}")
        except ImportError:
            print(f"[FAIL] {display_name} is not installed")
            missing.append(display_name)
    return missing


def check_commands(commands: Iterable[str]) -> list[str]:
    missing: list[str] = []
    for command in commands:
        if shutil.which(command):
            print(f"[OK]   {command}")
        else:
            print(f"[FAIL] {command} is not on PATH")
            missing.append(command)
    return missing


def check_cuda() -> None:
    import torch

    print("\nCUDA")
    if not torch.cuda.is_available():
        print("[WARN] CUDA is not available. CPU mode can work, but inference will be slow.")
        return

    print(f"[OK]   CUDA version: {torch.version.cuda}")
    print(f"[OK]   GPU count: {torch.cuda.device_count()}")
    for index in range(torch.cuda.device_count()):
        props = torch.cuda.get_device_properties(index)
        memory_gb = props.total_memory / 1024**3
        print(f"[OK]   GPU {index}: {torch.cuda.get_device_name(index)} ({memory_gb:.2f} GB)")


def run_model_smoke_test() -> bool:
    import torch
    import soundfile as sf
    from qwen_tts import Qwen3TTSModel

    print("\nModel smoke test")
    print("This may download model weights on first run.")
    try:
        device = "cuda:0" if torch.cuda.is_available() else "cpu"
        dtype = torch.bfloat16 if torch.cuda.is_available() else torch.float32
        model = Qwen3TTSModel.from_pretrained(
            "Qwen/Qwen3-TTS-12Hz-0.6B-CustomVoice",
            device_map=device,
            dtype=dtype,
        )
        wavs, sr = model.generate_custom_voice(
            text="你好，这是一段 Qwen3-TTS 环境测试语音。",
            language="Chinese",
            speaker="Vivian",
        )
        sf.write("test_output.wav", wavs[0], sr)
        print(f"[OK]   Generated test_output.wav at {sr} Hz")
        return True
    except Exception as exc:
        print(f"[FAIL] Model smoke test failed: {exc}")
        return False


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--with-model", action="store_true", help="load a small model and generate test_output.wav")
    args = parser.parse_args()

    failures: list[str] = []

    print("Core Python packages")
    failures.extend(check_imports(CORE_PACKAGES))

    print("\nAPI packages")
    failures.extend(check_imports(API_PACKAGES))

    print("\nWorkflow packages")
    failures.extend(check_imports(WORKFLOW_PACKAGES))

    print("\nExternal commands")
    failures.extend(check_commands(["ffmpeg", "ffprobe"]))

    check_cuda()

    if args.with_model and not run_model_smoke_test():
        failures.append("model smoke test")

    if failures:
        print("\nEnvironment check failed:")
        for failure in failures:
            print(f"- {failure}")
        print("\nInstall dependencies with: pip install -r requirements.txt")
        return 1

    print("\nEnvironment check passed.")
    print("Next: start_api_server.bat, start_workflow_app.bat, or python test_api_client.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
