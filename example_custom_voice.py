"""Generate speech with the Qwen3-TTS CustomVoice model."""

from __future__ import annotations

import argparse
import os
from pathlib import Path


DEFAULT_MODEL = os.getenv("QWEN_TTS_MODEL_PATH", "Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice")


def infer_runtime():
    import torch

    if torch.cuda.is_available():
        return "cuda:0", torch.bfloat16
    return "cpu", torch.float32


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", default=DEFAULT_MODEL, help="model path or Hugging Face model id")
    parser.add_argument("--text", default="你好，这是一段 Qwen3-TTS 内置音色测试。", help="text to synthesize")
    parser.add_argument("--language", default="Chinese", help="generation language")
    parser.add_argument("--speaker", default="Vivian", help="built-in speaker name")
    parser.add_argument("--instruct", default="自然、清晰、平稳。", help="voice style instruction")
    parser.add_argument("--output", default="outputs/examples/custom_voice.wav", help="output wav path")
    args = parser.parse_args()

    device, dtype = infer_runtime()
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    import soundfile as sf
    from qwen_tts import Qwen3TTSModel

    print(f"Loading CustomVoice model: {args.model}")
    print(f"Runtime: device={device}, dtype={dtype}")
    model = Qwen3TTSModel.from_pretrained(args.model, device_map=device, dtype=dtype)

    wavs, sr = model.generate_custom_voice(
        text=args.text,
        language=args.language,
        speaker=args.speaker,
        instruct=args.instruct or None,
    )
    sf.write(output_path, wavs[0], sr)
    print(f"Wrote {output_path} ({sr} Hz)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
