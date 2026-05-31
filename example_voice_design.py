"""Generate speech from a natural-language voice description."""

from __future__ import annotations

import argparse
import os
from pathlib import Path


DEFAULT_MODEL = os.getenv("QWEN_TTS_VOICE_DESIGN_MODEL_PATH", "Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign")


def infer_runtime():
    import torch

    if torch.cuda.is_available():
        return "cuda:0", torch.bfloat16
    return "cpu", torch.float32


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", default=DEFAULT_MODEL, help="model path or Hugging Face model id")
    parser.add_argument("--text", default="欢迎来到今天的节目，我们将一起了解这项新技术。", help="text to synthesize")
    parser.add_argument("--language", default="Chinese", help="generation language")
    parser.add_argument(
        "--instruct",
        default="一位温暖、沉稳、清晰的纪录片旁白，语速中等，距离感自然。",
        help="voice description",
    )
    parser.add_argument("--output", default="outputs/examples/voice_design.wav", help="output wav path")
    args = parser.parse_args()

    device, dtype = infer_runtime()
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    import soundfile as sf
    from qwen_tts import Qwen3TTSModel

    print(f"Loading VoiceDesign model: {args.model}")
    print(f"Runtime: device={device}, dtype={dtype}")
    model = Qwen3TTSModel.from_pretrained(args.model, device_map=device, dtype=dtype)

    wavs, sr = model.generate_voice_design(
        text=args.text,
        language=args.language,
        instruct=args.instruct,
    )
    sf.write(output_path, wavs[0], sr)
    print(f"Wrote {output_path} ({sr} Hz)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
