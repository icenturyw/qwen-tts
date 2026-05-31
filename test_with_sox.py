import os
import torch
import soundfile as sf
from qwen_tts import Qwen3TTSModel

# 添加 SoX 到 PATH
sox_path = r"C:\Program Files (x86)\sox-14-4-2"
if sox_path not in os.environ["PATH"]:
    os.environ["PATH"] = os.environ["PATH"] + ";" + sox_path

# 验证 SoX 是否可用
import subprocess
try:
    result = subprocess.run(["sox", "--version"], capture_output=True, text=True)
    print("✓ SoX is available:")
    print(result.stdout)
except FileNotFoundError:
    print("✗ SoX not found in PATH")

print("\nLoading model...")
model = Qwen3TTSModel.from_pretrained(
    "Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice",
    device_map="cuda:0",
    dtype=torch.bfloat16,
    attn_implementation="eager",
)

print("Generating audio with SoX support...")
wavs, sr = model.generate_custom_voice(
    text="你好，这是一个使用 SoX 的测试。",
    language="Chinese",
    speaker="Vivian",
)

output_file = "output_with_sox.wav"
print(f"Saving audio to {output_file}...")
sf.write(output_file, wavs[0], sr)
print(f"✓ Done! Audio saved to {output_file}")
print(f"  Sample rate: {sr} Hz")
print(f"  Duration: {len(wavs[0])/sr:.2f} seconds")
