"""Clone a voice from a reference audio file with Qwen3-TTS Base."""

from __future__ import annotations

import argparse
import os
from pathlib import Path


DEFAULT_MODEL = os.getenv("QWEN_TTS_CLONE_MODEL_PATH", "Qwen/Qwen3-TTS-12Hz-1.7B-Base")


def infer_runtime():
    import torch

    if torch.cuda.is_available():
        return "cuda:0", torch.bfloat16
    return "cpu", torch.float32


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", default=DEFAULT_MODEL, help="model path or Hugging Face model id")
    parser.add_argument("--ref-audio", required=True, help="reference audio path, URL, or supported base64 input")
    parser.add_argument("--ref-text", default="", help="transcript of the reference audio")
    parser.add_argument("--x-vector-only", action="store_true", help="use speaker embedding only; ref text may be empty")
    parser.add_argument("--text", default="这是一段使用克隆音色生成的新内容。", help="text to synthesize")
    parser.add_argument("--language", default="Chinese", help="generation language")
    parser.add_argument("--output", default="outputs/examples/voice_clone.wav", help="output wav path")
    args = parser.parse_args()

    if not args.x_vector_only and not args.ref_text.strip():
        parser.error("--ref-text is recommended for ICL clone mode; use --x-vector-only to omit it")

    device, dtype = infer_runtime()
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    import soundfile as sf
    from qwen_tts import Qwen3TTSModel

    print(f"Loading Base clone model: {args.model}")
    print(f"Runtime: device={device}, dtype={dtype}")
    model = Qwen3TTSModel.from_pretrained(args.model, device_map=device, dtype=dtype)

    wavs, sr = model.generate_voice_clone(
        text=args.text,
        language=args.language,
        ref_audio=args.ref_audio,
        ref_text=args.ref_text.strip() or None,
        x_vector_only_mode=args.x_vector_only,
    )
    sf.write(output_path, wavs[0], sr)
    print(f"Wrote {output_path} ({sr} Hz)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
