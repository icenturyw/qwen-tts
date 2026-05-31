"""HTTP API server for local Qwen3-TTS inference."""

from __future__ import annotations

import asyncio
import base64
import io
import os
import threading
import time
from contextlib import asynccontextmanager
from functools import lru_cache
from typing import Optional, Union

import uvicorn
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field


@asynccontextmanager
async def lifespan(app: FastAPI):
    await load_model()
    yield


app = FastAPI(title="Qwen3-TTS API Server", version="1.1.0", lifespan=lifespan)

model = None
model_kind: Optional[str] = None
model_lock = threading.Lock()

ROOT = os.path.dirname(os.path.abspath(__file__))


def load_dotenv() -> None:
    env_path = os.path.join(ROOT, ".env")
    if not os.path.exists(env_path):
        return
    with open(env_path, "r", encoding="utf-8") as env_file:
        for raw_line in env_file:
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            key = key.strip()
            value = value.strip().strip('"').strip("'")
            os.environ.setdefault(key, value)


load_dotenv()


@lru_cache(maxsize=1)
def get_torch():
    import torch

    return torch


def runtime_config():
    torch = get_torch()
    device = "cuda:0" if torch.cuda.is_available() else "cpu"
    dtype = torch.bfloat16 if torch.cuda.is_available() else torch.float32
    return torch, device, dtype


def env_bool(name: str, default: bool = False) -> bool:
    value = os.environ.get(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


class TTSRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=8000)
    language: str = Field(default="Auto", max_length=64)
    speaker: str = Field(default="Vivian", max_length=64)
    instruct: str = Field(default="", max_length=2000)


class VoiceDesignRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=8000)
    language: str = Field(default="Chinese", max_length=64)
    instruct: str = Field(..., min_length=1, max_length=2000)


class VoiceCloneRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=8000)
    language: str = Field(default="Chinese", max_length=64)
    ref_audio: str = Field(..., min_length=1)
    ref_text: str = Field(default="", max_length=4000)
    x_vector_only_mode: bool = False


def model_path_for(kind: str) -> str:
    if kind not in {"custom", "clone"}:
        raise ValueError(f"Unsupported model kind: {kind}")
    env_name = "QWEN_TTS_CLONE_MODEL_PATH" if kind == "clone" else "QWEN_TTS_MODEL_PATH"
    default_dir = "Qwen3-TTS-12Hz-1.7B-Base" if kind == "clone" else "Qwen3-TTS-12Hz-1.7B-CustomVoice"
    fallback_id = "Qwen/Qwen3-TTS-12Hz-1.7B-Base" if kind == "clone" else "Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice"
    path = os.environ.get(env_name) or os.path.join(ROOT, "models", default_dir)
    return path if os.path.exists(path) else fallback_id


def ensure_model(kind: str):
    global model, model_kind
    from qwen_tts import Qwen3TTSModel

    torch, device, dtype = runtime_config()
    if kind not in {"custom", "clone"}:
        raise ValueError(f"Unsupported model kind: {kind}")
    if model is not None and model_kind == kind:
        return model
    if model is not None:
        print(f"Switching model: {model_kind} -> {kind}", flush=True)
        del model
        model = None
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
    path = model_path_for(kind)
    print(f"Loading {kind} model from: {path}", flush=True)
    print(f"Device: {device}, dtype: {dtype}", flush=True)
    model = Qwen3TTSModel.from_pretrained(path, device_map=device, dtype=dtype)
    model_kind = kind
    return model


async def load_model():
    if env_bool("QWEN_TTS_SKIP_STARTUP_LOAD"):
        print("QWEN_TTS_SKIP_STARTUP_LOAD is enabled; model will load on first request.", flush=True)
        return
    print("Loading Qwen3-TTS model...", flush=True)
    ensure_model("custom")
    print("Qwen3-TTS model loaded.", flush=True)


def encode_wav_response(wav, sr: int) -> dict[str, Union[str, int]]:
    import soundfile as sf

    buffer = io.BytesIO()
    sf.write(buffer, wav, sr, format="WAV")
    buffer.seek(0)
    audio_base64 = base64.b64encode(buffer.read()).decode("utf-8")
    return {
        "audio": audio_base64,
        "sample_rate": sr,
        "format": "wav",
    }


def run_custom_voice(request: TTSRequest):
    with model_lock:
        active_model = ensure_model("custom")
        started = time.time()
        print(
            f"[TTS] start speaker={request.speaker} language={request.language} chars={len(request.text)}",
            flush=True,
        )
        wavs, sr = active_model.generate_custom_voice(
            text=request.text,
            language=request.language,
            speaker=request.speaker,
            instruct=request.instruct if request.instruct else None,
        )
        print(f"[TTS] done chars={len(request.text)} elapsed={time.time() - started:.1f}s", flush=True)
        return encode_wav_response(wavs[0], sr)


def run_voice_design(request: VoiceDesignRequest):
    with model_lock:
        active_model = ensure_model("custom")
        started = time.time()
        print(f"[VoiceDesign] start language={request.language} chars={len(request.text)}", flush=True)
        wavs, sr = active_model.generate_voice_design(
            text=request.text,
            language=request.language,
            instruct=request.instruct,
        )
        print(f"[VoiceDesign] done chars={len(request.text)} elapsed={time.time() - started:.1f}s", flush=True)
        return encode_wav_response(wavs[0], sr)


def run_voice_clone(request: VoiceCloneRequest):
    with model_lock:
        active_model = ensure_model("clone")
        started = time.time()
        print(
            f"[VoiceClone] start language={request.language} chars={len(request.text)} "
            f"x_vector_only={request.x_vector_only_mode}",
            flush=True,
        )
        wavs, sr = active_model.generate_voice_clone(
            text=request.text,
            language=request.language,
            ref_audio=request.ref_audio,
            ref_text=(request.ref_text.strip() or None),
            x_vector_only_mode=bool(request.x_vector_only_mode),
        )
        print(f"[VoiceClone] done chars={len(request.text)} elapsed={time.time() - started:.1f}s", flush=True)
        return encode_wav_response(wavs[0], sr)


@app.get("/")
async def root():
    return {
        "name": "Qwen3-TTS API Server",
        "version": app.version,
        "endpoints": {
            "POST /tts": "Custom voice text-to-speech",
            "POST /voice-design": "Voice design",
            "POST /voice-clone": "Voice clone",
            "GET /speakers": "Supported speakers",
            "GET /languages": "Supported languages",
            "GET /health": "Runtime health check",
            "GET /status": "Runtime status",
        },
    }


@app.get("/health")
async def health():
    try:
        torch, device, dtype = runtime_config()
        cuda_available = torch.cuda.is_available()
        dtype_name = str(dtype).replace("torch.", "")
    except Exception as exc:
        device = "unavailable"
        dtype_name = "unavailable"
        cuda_available = False
        runtime_error = str(exc)
    else:
        runtime_error = ""
    return {
        "status": "ok",
        "device": device,
        "dtype": dtype_name,
        "cuda_available": cuda_available,
        "model_loaded": model is not None,
        "model_kind": model_kind,
        "runtime_error": runtime_error,
        "models": {
            "custom": model_path_for("custom"),
            "clone": model_path_for("clone"),
        },
    }


@app.get("/status")
async def status():
    return await health()


@app.get("/speakers")
async def get_speakers():
    try:
        active_model = ensure_model("custom")
        return {"speakers": active_model.get_supported_speakers()}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.get("/languages")
async def get_languages():
    try:
        active_model = ensure_model("custom")
        return {"languages": active_model.get_supported_languages()}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.post("/tts")
async def text_to_speech(request: TTSRequest):
    try:
        return await asyncio.to_thread(run_custom_voice, request)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.post("/voice-clone")
async def voice_clone(request: VoiceCloneRequest):
    try:
        return await asyncio.to_thread(run_voice_clone, request)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.post("/voice-design")
async def voice_design(request: VoiceDesignRequest):
    try:
        return await asyncio.to_thread(run_voice_design, request)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


def main() -> None:
    host = os.environ.get("QWEN_TTS_HOST", "0.0.0.0")
    port = int(os.environ.get("QWEN_TTS_PORT", "8080"))
    print("=" * 50)
    print("  Qwen3-TTS API Server")
    print("=" * 50)
    print(f"Service: http://{host}:{port}")
    print(f"Docs: http://{host}:{port}/docs")
    print()
    uvicorn.run(app, host=host, port=port)


if __name__ == "__main__":
    main()
