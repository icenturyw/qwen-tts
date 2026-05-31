from __future__ import annotations

import base64
import json
import hashlib
import os
import random
import re
import shutil
import subprocess
import time
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import gradio as gr
import requests
from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parent
OUTPUT_ROOT = ROOT / "outputs" / "workflows"
DEFAULT_BASE_URL = "http://38.60.91.65/v1"
DEFAULT_TEXT_MODEL = "gpt-5-5"
DEFAULT_IMAGE_MODEL = "gpt-image-2"
DEFAULT_TTS_URL = "http://localhost:8080"
VIDEO_SIZE = (1080, 1920)
IMAGE_RETRY_COUNT = 3
IMAGE_RETRY_BASE_DELAY = 2.0
IMAGE_REQUEST_TIMEOUT = 200
TTS_REQUEST_TIMEOUT = 1800
TTS_FALLBACK_TO_SCENES = True
TTS_FULL_TEXT_MAX_CHARS = 2000
DEFAULT_IMAGE_STYLE = "写实纪实"
IMAGE_STYLE_PRESETS = {
    "写实纪实": "写实摄影风格，真实自然光，人物和场景可信，适合知识类短视频。",
    "电影感": "电影剧照风格，高级布光，浅景深，克制的戏剧张力，画面有叙事感。",
    "商业科技": "现代商业科技视觉，干净构图，冷静专业，适合 AI、财经、效率主题。",
    "温暖生活": "温暖生活方式摄影，柔和自然光，亲切、有烟火气，适合情感和成长主题。",
    "国风插画": "精致国风数字插画，含蓄雅致，东方色彩，适合文化、历史、哲理主题。",
    "扁平插画": "现代扁平插画，形状清晰，色彩简洁，适合解释型和科普型内容。",
}
DEFAULT_SPEAKER = "Vivian"
DEFAULT_TONE = "平稳纪实"
TONE_PRESETS = {
    "平稳纪实": "平稳、客观、克制，像人文纪录片旁白。",
    "温暖讲述": "温暖、亲近、真诚，有陪伴感，但不过度煽情。",
    "知识解说": "清晰、理性、条理感强，适合解释背景和逻辑。",
    "新闻播报": "正式、干净、节奏稳定，适合事实信息密集内容。",
    "轻松口语": "自然、松弛、像朋友讲述，但保持清楚专业。",
    "深沉思考": "低调、留白、有思考感，适合社会议题和人生主题。",
}
SPEAKER_CHOICES = ["Vivian", "Serena", "Uncle_Fu", "Dylan", "Eric", "Ryan", "Aiden", "Ono_Anna", "Sohee"]
ALLOWED_SPEAKERS = set(SPEAKER_CHOICES)
VOICE_MODE_PRESET = "内置音色"
VOICE_MODE_CLONE = "克隆音色"
VOICE_MODE_CHOICES = [VOICE_MODE_PRESET, VOICE_MODE_CLONE]
DEFAULT_VISUAL_BIBLE = (
    "全片保持同一套视觉系统：同一画幅比例、同一摄影/插画风格、同一色彩倾向、同一光线质感、"
    "同一镜头语言和细节密度。不要每张图更换时代、媒介、主角长相、服装风格或画面质感。"
)
PREVIEW_TEXT = "你好，这是一段说话人和整体语气试听。声音会尽量保持稳定、自然、清晰。"
PREVIEW_DIR = OUTPUT_ROOT / "_speaker_previews"
CLONE_VOICE_ROOT = ROOT / "outputs" / "clone_voices"


def tone_prompt(tone: str) -> str:
    return TONE_PRESETS.get(tone, TONE_PRESETS[DEFAULT_TONE])


def locked_tts_instruct(speaker: str = DEFAULT_SPEAKER, tone: str = DEFAULT_TONE) -> str:
    return (
        f"始终保持同一位 {speaker} 说话人的自然音色，声音稳定、亲近、清晰；"
        "语速中等，全片使用完全一致的音色、音高、气息、距离感和播报状态；"
        "不要根据段落、分镜画面、字幕内容或 emotion 字段改变角色身份、情绪强度、播报方式或表演状态；"
        "不要突然拔高音量，不要夸张表演，不要哭腔、喊叫或短剧腔。"
        f"整体语气：{tone_prompt(tone)}"
        "整篇必须像同一次录音里的连续口播，只允许非常细微的重音变化。"
    )


TTS_BASE_PERSONA = locked_tts_instruct(DEFAULT_SPEAKER, DEFAULT_TONE)
TTS_LOCKED_INSTRUCT = TTS_BASE_PERSONA

@dataclass
class WorkflowConfig:
    llm_base_url: str
    api_key: str
    text_model: str
    image_model: str
    tts_base_url: str


def load_dotenv() -> None:
    env_path = ROOT / ".env"
    if not env_path.exists():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        os.environ.setdefault(key, value)


def get_config() -> WorkflowConfig:
    load_dotenv()
    base_url = os.getenv("CHATGPT2API_BASE_URL", DEFAULT_BASE_URL).rstrip("/")
    api_key = os.getenv("CHATGPT2API_API_KEY", "").strip()
    return WorkflowConfig(
        llm_base_url=base_url,
        api_key=api_key,
        text_model=os.getenv("WORKFLOW_TEXT_MODEL", DEFAULT_TEXT_MODEL).strip() or DEFAULT_TEXT_MODEL,
        image_model=os.getenv("WORKFLOW_IMAGE_MODEL", DEFAULT_IMAGE_MODEL).strip() or DEFAULT_IMAGE_MODEL,
        tts_base_url=os.getenv("QWEN_TTS_BASE_URL", DEFAULT_TTS_URL).rstrip("/"),
    )


def default_speaker() -> str:
    load_dotenv()
    speaker = os.getenv("WORKFLOW_DEFAULT_SPEAKER", DEFAULT_SPEAKER).strip() or DEFAULT_SPEAKER
    return speaker if speaker in ALLOWED_SPEAKERS else DEFAULT_SPEAKER


def default_tone() -> str:
    load_dotenv()
    tone = os.getenv("WORKFLOW_DEFAULT_TONE", DEFAULT_TONE).strip() or DEFAULT_TONE
    return tone if tone in TONE_PRESETS else DEFAULT_TONE


def image_retry_count() -> int:
    try:
        return max(1, int(os.getenv("WORKFLOW_IMAGE_RETRIES", str(IMAGE_RETRY_COUNT))))
    except ValueError:
        return IMAGE_RETRY_COUNT


def image_request_timeout() -> int:
    try:
        return max(1, int(os.getenv("WORKFLOW_IMAGE_TIMEOUT", str(IMAGE_REQUEST_TIMEOUT))))
    except ValueError:
        return IMAGE_REQUEST_TIMEOUT


def tts_request_timeout() -> int:
    try:
        return max(30, int(os.getenv("WORKFLOW_TTS_TIMEOUT", str(TTS_REQUEST_TIMEOUT))))
    except ValueError:
        return TTS_REQUEST_TIMEOUT


def tts_fallback_to_scenes() -> bool:
    return os.getenv("WORKFLOW_TTS_FALLBACK_TO_SCENES", "1").strip().lower() not in {"0", "false", "no", "off"}


def tts_full_text_max_chars() -> int:
    try:
        return max(1, int(os.getenv("WORKFLOW_TTS_FULL_TEXT_MAX_CHARS", str(TTS_FULL_TEXT_MAX_CHARS))))
    except ValueError:
        return TTS_FULL_TEXT_MAX_CHARS


def make_run_dir() -> Path:
    OUTPUT_ROOT.mkdir(parents=True, exist_ok=True)
    run_id = time.strftime("%Y%m%d_%H%M%S")
    path = OUTPUT_ROOT / run_id
    counter = 1
    while path.exists():
        path = OUTPUT_ROOT / f"{run_id}_{counter}"
        counter += 1
    (path / "images").mkdir(parents=True)
    (path / "audio").mkdir(parents=True)
    return path


def safe_json_loads(text: str) -> dict[str, Any]:
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.S)
        if match:
            return json.loads(match.group(1))
        start = text.find("{")
        end = text.rfind("}")
        if start != -1 and end != -1 and end > start:
            return json.loads(text[start : end + 1])
        raise


def normalize_speaker(speaker: Any) -> str:
    speaker_text = str(speaker or default_speaker()).strip()
    return speaker_text if speaker_text in ALLOWED_SPEAKERS else default_speaker()


def safe_filename(value: str) -> str:
    slug = re.sub(r"[^A-Za-z0-9_-]+", "_", value).strip("_")
    digest = hashlib.sha1(value.encode("utf-8")).hexdigest()[:10]
    return f"{slug}_{digest}" if slug else digest


def preview_audio_path(speaker: str, tone: str) -> Path:
    selected_speaker = normalize_speaker(speaker)
    selected_tone = tone or default_tone()
    if selected_tone not in TONE_PRESETS:
        selected_tone = default_tone()
    return PREVIEW_DIR / f"{selected_speaker}_{safe_filename(selected_tone)}.wav"


def cached_audio_exists(path: Path) -> bool:
    return path.exists() and path.is_file() and path.stat().st_size > 44


def clone_profile_id(name: str) -> str:
    return safe_filename(name.strip() or time.strftime("clone_%Y%m%d_%H%M%S"))


def clone_profile_dir(profile_name: str) -> Path:
    return CLONE_VOICE_ROOT / clone_profile_id(profile_name)


def clone_profile_manifest_path(profile_dir: Path) -> Path:
    return profile_dir / "profile.json"


def list_clone_voice_profiles() -> list[str]:
    if not CLONE_VOICE_ROOT.exists():
        return []
    profiles = []
    for path in sorted(CLONE_VOICE_ROOT.iterdir(), key=lambda p: p.stat().st_mtime, reverse=True):
        manifest_path = clone_profile_manifest_path(path)
        if not path.is_dir() or not manifest_path.exists():
            continue
        try:
            data = safe_json_loads(manifest_path.read_text(encoding="utf-8"))
            display_name = str(data.get("name") or path.name).strip()
            if display_name:
                profiles.append(display_name)
        except Exception:
            profiles.append(path.name)
    return profiles


def find_clone_profile(profile_name: str) -> dict[str, Any]:
    if not profile_name:
        raise gr.Error("请选择克隆音色版本。")
    direct = clone_profile_dir(profile_name)
    candidates = [direct] if direct.exists() else []
    if CLONE_VOICE_ROOT.exists():
        candidates.extend(path for path in CLONE_VOICE_ROOT.iterdir() if path.is_dir() and path not in candidates)
    for path in candidates:
        manifest_path = clone_profile_manifest_path(path)
        if not manifest_path.exists():
            continue
        try:
            data = safe_json_loads(manifest_path.read_text(encoding="utf-8"))
        except Exception:
            continue
        if data.get("name") == profile_name or path.name == profile_name or path.name == clone_profile_id(profile_name):
            audio_path = Path(data.get("ref_audio", ""))
            if not audio_path.is_absolute():
                audio_path = path / audio_path
            if not audio_path.exists():
                raise gr.Error(f"克隆音色参考音频不存在：{audio_path}")
            data["ref_audio"] = str(audio_path)
            return data
    raise gr.Error(f"未找到克隆音色版本：{profile_name}")


def make_consistent_tts_instruct(scene_instruction: Any) -> str:
    return locked_tts_instruct(default_speaker(), default_tone())


def apply_voice(plan: dict[str, Any], speaker: str, tone: str | None = None) -> dict[str, Any]:
    selected = normalize_speaker(speaker)
    selected_tone = tone or plan.get("tone") or default_tone()
    if selected_tone not in TONE_PRESETS:
        selected_tone = default_tone()
    plan["speaker"] = selected
    plan["tone"] = selected_tone
    plan["voice_profile"] = locked_tts_instruct(selected, selected_tone)
    for scene in plan.get("scenes", []):
        if isinstance(scene, dict):
            scene["tts_instruct"] = plan["voice_profile"]
    return plan


def normalize_visual_bible(value: Any, image_style: str) -> str:
    raw = str(value or "").strip()
    if not raw:
        raw = DEFAULT_VISUAL_BIBLE
    return f"{raw}\n统一风格预设：{style_prompt(image_style)}"


def style_prompt(image_style: str) -> str:
    return IMAGE_STYLE_PRESETS.get(image_style, IMAGE_STYLE_PRESETS[DEFAULT_IMAGE_STYLE])


def validate_plan(plan: dict[str, Any]) -> dict[str, Any]:
    scenes = plan.get("scenes")
    if not isinstance(scenes, list) or not scenes:
        raise ValueError("模型返回缺少 scenes 数组。")
    for index, scene in enumerate(scenes, start=1):
        if not isinstance(scene, dict):
            raise ValueError(f"第 {index} 个分镜不是对象。")
        scene.setdefault("id", index)
        scene.setdefault("visual", scene.get("image_prompt", ""))
        scene.setdefault("narration", "")
        scene.setdefault("subtitle", scene.get("narration", ""))
        scene.setdefault("emotion", "自然、清晰、有轻微感染力")
        scene["tts_instruct"] = make_consistent_tts_instruct(scene.get("tts_instruct") or scene["emotion"])
        scene.setdefault("image_prompt", scene["visual"])
        scene.setdefault("duration_hint", 8)
    plan.setdefault("title", "未命名视频")
    plan.setdefault("summary", "")
    plan.setdefault("style", "知识型短视频")
    plan.setdefault("audience", "泛知识内容受众")
    plan["speaker"] = normalize_speaker(plan.get("speaker", default_speaker()))
    plan.setdefault("language", "Chinese")
    plan.setdefault("aspect_ratio", "9:16")
    plan.setdefault("target_duration", "60-90秒")
    plan["voice_profile"] = locked_tts_instruct(default_speaker(), default_tone())
    plan.setdefault("image_style", DEFAULT_IMAGE_STYLE)
    plan["visual_bible"] = normalize_visual_bible(plan.get("visual_bible"), plan["image_style"])
    apply_voice(plan, plan["speaker"], plan.get("tone", default_tone()))
    return plan


def chat_json(title: str, article: str, image_style: str, speaker: str, tone: str) -> dict[str, Any]:
    config = get_config()
    if not config.api_key:
        raise RuntimeError("缺少 CHATGPT2API_API_KEY。请在环境变量或 .env 中配置。")

    system_prompt = (
        "你是短视频编导、口播文案和分镜导演。只输出严格 JSON，不要 Markdown。"
        "根据题目和文章正文自动判断视频风格、受众和表达角度。"
        "默认中文、竖屏 9:16、60-90 秒、6 到 10 个分镜。"
        f"TTS speaker 必须使用用户选择的 {speaker}。"
        f"整体语气必须使用：{tone_prompt(tone)}"
        "所有 tts_instruct 必须完全一致，不要按分镜改变声音状态。"
        "图片提示词必须遵循用户选择的生图风格。"
        "必须生成 visual_bible，锁定全片统一主角/场景/色彩/镜头/质感；每个 image_prompt 都要服从 visual_bible。"
    )
    user_prompt = {
        "task": "根据题目和文章正文生成可成片的口播文稿与分镜 JSON。",
        "title": title,
        "article": article,
        "image_style": image_style,
        "image_style_description": style_prompt(image_style),
        "speaker": speaker,
        "tone": tone,
        "tone_description": tone_prompt(tone),
        "voice_profile": locked_tts_instruct(speaker, tone),
        "schema": {
            "title": "视频标题",
            "summary": "一句话简介",
            "style": "视频风格",
            "audience": "目标受众",
            "speaker": "Qwen3-TTS speaker",
            "tone": "整体语气",
            "voice_profile": "稳定的全片声音人设",
            "image_style": "用户选择的生图风格",
            "visual_bible": "全片视觉一致性说明，锁定角色、场景、色彩、镜头、材质、光线和禁忌变化",
            "language": "Chinese",
            "target_duration": "60-90秒",
            "scenes": [
                {
                    "id": 1,
                    "visual": "画面内容说明",
                    "narration": "该分镜完整口播词",
                    "subtitle": "屏幕字幕，尽量短于 narration",
                    "emotion": "情绪说明",
                    "tts_instruct": "必须与 voice_profile 完全一致",
                    "image_prompt": "适合 gpt-image-2 的中文图片提示词，写清竖屏构图、主体、风格、禁止文字水印",
                    "duration_hint": 8,
                }
            ],
        },
    }
    body = {
        "model": config.text_model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": json.dumps(user_prompt, ensure_ascii=False)},
        ],
        "temperature": 0.7,
        "response_format": {"type": "json_object"},
    }
    response = requests.post(
        f"{config.llm_base_url}/chat/completions",
        headers={"Authorization": f"Bearer {config.api_key}", "Content-Type": "application/json"},
        json=body,
        timeout=180,
    )
    response.raise_for_status()
    data = response.json()
    content = data["choices"][0]["message"]["content"]
    return validate_plan(safe_json_loads(content))


def generate_script(title: str, article: str, image_style: str, speaker: str, tone: str) -> tuple[str, str]:
    if not title.strip() or not article.strip():
        raise gr.Error("请填写题目和文章正文。")
    try:
        selected_speaker = normalize_speaker(speaker)
        selected_tone = tone or default_tone()
        if selected_tone not in TONE_PRESETS:
            selected_tone = default_tone()
        plan = chat_json(title.strip(), article.strip(), image_style or DEFAULT_IMAGE_STYLE, selected_speaker, selected_tone)
        plan["image_style"] = image_style or DEFAULT_IMAGE_STYLE
        apply_voice(plan, selected_speaker, selected_tone)
    except Exception as exc:
        raise gr.Error(f"生成文稿/分镜失败：{exc}") from exc
    pretty = json.dumps(plan, ensure_ascii=False, indent=2)
    return pretty, build_preview(plan)


def build_preview(plan: dict[str, Any]) -> str:
    lines = [
        f"# {plan.get('title', '')}",
        "",
        f"简介：{plan.get('summary', '')}",
        f"风格：{plan.get('style', '')}",
        f"生图风格：{plan.get('image_style', DEFAULT_IMAGE_STYLE)}",
        f"受众：{plan.get('audience', '')}",
        f"声音：{plan.get('speaker', default_speaker())} / {plan.get('language', 'Chinese')}",
        f"整体语气：{plan.get('tone', default_tone())}",
        f"声音控制：{plan.get('voice_profile', locked_tts_instruct(default_speaker(), default_tone()))}",
        f"视觉一致性：{plan.get('visual_bible', DEFAULT_VISUAL_BIBLE)}",
        "",
    ]
    for scene in plan.get("scenes", []):
        lines.extend(
            [
                f"## 分镜 {scene.get('id')}",
                f"画面：{scene.get('visual', '')}",
                f"口播：{scene.get('narration', '')}",
                f"情绪：{scene.get('tts_instruct') or scene.get('emotion', '')}",
                "",
            ]
        )
    return "\n".join(lines)


def image_from_response(data: dict[str, Any], output_path: Path) -> None:
    item = data.get("data", [{}])[0]
    b64 = item.get("b64_json") or item.get("b64")
    if b64:
        output_path.write_bytes(base64.b64decode(b64))
        return
    url = item.get("url")
    if url:
        with urllib.request.urlopen(url, timeout=120) as resp:
            output_path.write_bytes(resp.read())
        return
    raise ValueError("图片接口响应中没有 b64_json 或 url。")


def should_retry_image_error(exc: Exception) -> bool:
    if isinstance(exc, (TimeoutError, requests.Timeout, requests.ConnectionError, urllib.error.URLError)):
        return True
    if isinstance(exc, requests.HTTPError) and exc.response is not None:
        return exc.response.status_code in {408, 409, 425, 429, 500, 502, 503, 504}
    return False


def format_image_error(exc: Exception) -> str:
    if isinstance(exc, requests.HTTPError) and exc.response is not None:
        body = exc.response.text[:500].replace("\n", " ")
        return f"HTTP {exc.response.status_code}: {body}"
    return str(exc)


def request_image_once(prompt: str, output_path: Path, image_style: str, visual_bible: str) -> None:
    config = get_config()
    body = {
        "model": config.image_model,
        "prompt": (
            f"全片视觉一致性圣经，必须严格遵守：{visual_bible}\n"
            "本张图只改变分镜动作和构图，不改变整体美术体系、人物设定、色彩、光线和材质。\n"
            f"{prompt}\n"
            f"统一生图风格：{style_prompt(image_style)}\n"
            "竖屏 9:16，适合 1080x1920 短视频，画面干净，不要文字、水印、logo。"
        ),
        "size": "1024x1792",
        "n": 1,
    }
    response = requests.post(
        f"{config.llm_base_url}/images/generations",
        headers={"Authorization": f"Bearer {config.api_key}", "Content-Type": "application/json"},
        json=body,
        timeout=image_request_timeout(),
    )
    response.raise_for_status()
    image_from_response(response.json(), output_path)


def generate_image(prompt: str, output_path: Path, image_style: str, visual_bible: str) -> int:
    attempts = image_retry_count()
    last_error: Exception | None = None
    for attempt in range(1, attempts + 1):
        try:
            request_image_once(prompt, output_path, image_style, visual_bible)
            return attempt
        except Exception as exc:
            last_error = exc
            if attempt >= attempts or not should_retry_image_error(exc):
                break
            delay = IMAGE_RETRY_BASE_DELAY * (2 ** (attempt - 1)) + random.uniform(0, 0.8)
            time.sleep(delay)
    raise RuntimeError(f"图片生成失败，已尝试 {attempts} 次。最后错误：{format_image_error(last_error)}") from last_error


def placeholder_image(text: str, output_path: Path) -> None:
    image = Image.new("RGB", VIDEO_SIZE, (24, 28, 34))
    draw = ImageDraw.Draw(image)
    try:
        font = ImageFont.truetype("msyh.ttc", 48)
        small = ImageFont.truetype("msyh.ttc", 34)
    except OSError:
        font = ImageFont.load_default()
        small = ImageFont.load_default()
    draw.rectangle((70, 120, 1010, 1800), outline=(82, 126, 174), width=4)
    draw.text((110, 170), "图片生成失败，占位图", fill=(236, 240, 245), font=font)
    wrapped = wrap_text(text, 22)
    draw.multiline_text((110, 280), wrapped[:900], fill=(196, 205, 215), font=small, spacing=14)
    image.save(output_path)


def wrap_text(text: str, width: int) -> str:
    chunks = []
    line = ""
    for char in text:
        line += char
        if len(line) >= width or char in "。！？；":
            chunks.append(line)
            line = ""
    if line:
        chunks.append(line)
    return "\n".join(chunks)


def save_tts(
    text: str,
    speaker: str,
    language: str,
    instruct: str,
    output_path: Path,
    timeout: int | None = None,
    voice_mode: str = VOICE_MODE_PRESET,
    clone_ref_audio: str | None = None,
    clone_ref_text: str | None = None,
    clone_x_vector_only: bool = False,
) -> None:
    config = get_config()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    is_clone = voice_mode == VOICE_MODE_CLONE
    if is_clone:
        if not clone_ref_audio:
            raise RuntimeError("克隆音色模式需要上传参考音频。")
        if not clone_x_vector_only and not (clone_ref_text or "").strip():
            raise RuntimeError("克隆音色默认 ICL 模式需要填写参考音频对应文本；或勾选 x-vector only。")
        endpoint = "voice-clone"
        payload = {
            "text": text,
            "language": language or "Chinese",
            "ref_audio": clone_ref_audio,
            "ref_text": clone_ref_text or "",
            "x_vector_only_mode": bool(clone_x_vector_only),
        }
    else:
        endpoint = "tts"
        payload = {
            "text": text,
            "language": language or "Chinese",
            "speaker": speaker or default_speaker(),
            "instruct": instruct or "",
        }
    try:
        response = requests.post(f"{config.tts_base_url}/{endpoint}", json=payload, timeout=timeout or tts_request_timeout())
        response.raise_for_status()
        data = response.json()
        audio = data.get("audio")
        if not audio:
            raise RuntimeError(f"TTS 响应缺少 audio 字段：{str(data)[:300]}")
        output_path.write_bytes(base64.b64decode(audio))
    except requests.Timeout as exc:
        raise RuntimeError(
            f"TTS 请求超时，文本长度 {len(text)} 字，超时设置 {timeout or tts_request_timeout()} 秒。"
            "可提高 WORKFLOW_TTS_TIMEOUT，或启用按分镜回退。"
        ) from exc
    except requests.HTTPError as exc:
        detail = response.text[:500].replace("\n", " ") if "response" in locals() else str(exc)
        raise RuntimeError(f"TTS HTTP {response.status_code}: {detail}") from exc


def generate_scene_images(
    scenes: list[dict[str, Any]],
    run_dir: Path,
    plan: dict[str, Any],
    progress: gr.Progress,
    completed_steps: int,
    total_steps: int,
    force: bool = False,
) -> list[Path]:
    image_style = plan.get("image_style", DEFAULT_IMAGE_STYLE)
    visual_bible = plan.get("visual_bible", normalize_visual_bible("", image_style))
    max_workers = max(1, int(os.getenv("WORKFLOW_IMAGE_CONCURRENCY", "3")))
    max_workers = min(max_workers, len(scenes))
    image_paths: list[Path | None] = [run_dir / "images" / f"scene_{index:02d}.png" for index in range(1, len(scenes) + 1)]
    items_to_generate: list[tuple[int, dict[str, Any]]] = []
    for index, scene in enumerate(scenes, start=1):
        image_path = run_dir / "images" / f"scene_{index:02d}.png"
        if force or not image_path.exists():
            items_to_generate.append((index, scene))

    if not items_to_generate:
        progress(1.0, desc="所有分镜图已存在，已跳过生图")
        return [path for path in image_paths if path is not None]

    def worker(item: tuple[int, dict[str, Any]]) -> tuple[int, Path, int, Exception | None]:
        index, scene = item
        image_path = run_dir / "images" / f"scene_{index:02d}.png"
        try:
            attempts = generate_image(
                scene.get("image_prompt") or scene.get("visual") or plan["title"],
                image_path,
                image_style,
                visual_bible,
            )
            return index, image_path, attempts, None
        except Exception as exc:
            placeholder_image(f"{scene.get('visual', '')}\n\n错误：{exc}", image_path)
            return index, image_path, image_retry_count(), exc

    max_workers = min(max_workers, len(items_to_generate))
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = [executor.submit(worker, item) for item in items_to_generate]
        for done_count, future in enumerate(as_completed(futures), start=1):
            index, image_path, attempts, exc = future.result()
            image_paths[index - 1] = image_path
            completed = completed_steps + done_count
            desc = f"分镜图完成 {done_count}/{len(items_to_generate)}"
            if attempts > 1:
                desc += f"，第 {index} 张重试 {attempts - 1} 次"
            if exc:
                desc += "，有图片使用占位图"
            progress(completed / total_steps, desc=desc)

    return [path for path in image_paths if path is not None]


def ffprobe_duration(path: Path) -> float:
    result = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(path),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    return max(float(result.stdout.strip()), 0.1)


def srt_time(seconds: float) -> str:
    millis = int(round(seconds * 1000))
    h = millis // 3_600_000
    millis %= 3_600_000
    m = millis // 60_000
    millis %= 60_000
    s = millis // 1000
    ms = millis % 1000
    return f"{h:02}:{m:02}:{s:02},{ms:03}"


def write_srt(scenes: list[dict[str, Any]], durations: list[float], path: Path) -> None:
    cursor = 0.0
    blocks = []
    for index, (scene, duration) in enumerate(zip(scenes, durations), start=1):
        start = cursor
        end = cursor + duration
        text = scene.get("subtitle") or scene.get("narration") or ""
        blocks.append(f"{index}\n{srt_time(start)} --> {srt_time(end)}\n{text}\n")
        cursor = end
    path.write_text("\n".join(blocks), encoding="utf-8")


def normalize_image(input_path: Path, output_path: Path) -> None:
    with Image.open(input_path) as src:
        src = src.convert("RGB")
        src.thumbnail(VIDEO_SIZE, Image.Resampling.LANCZOS)
        canvas = Image.new("RGB", VIDEO_SIZE, (0, 0, 0))
        x = (VIDEO_SIZE[0] - src.width) // 2
        y = (VIDEO_SIZE[1] - src.height) // 2
        canvas.paste(src, (x, y))
        canvas.save(output_path, quality=95)


def build_video(run_dir: Path, scenes: list[dict[str, Any]], image_paths: list[Path], audio_paths: list[Path]) -> Path:
    durations = [ffprobe_duration(path) for path in audio_paths]
    write_srt(scenes, durations, run_dir / "subtitles.srt")

    segment_paths = []
    for index, (image_path, audio_path, duration) in enumerate(zip(image_paths, audio_paths, durations), start=1):
        normalized = run_dir / "images" / f"scene_{index:02d}_normalized.jpg"
        segment = run_dir / f"segment_{index:02d}.mp4"
        normalize_image(image_path, normalized)
        frames = max(int(duration * 30), 1)
        vf = (
            "scale=1080:1920:force_original_aspect_ratio=increase,"
            "crop=1080:1920,"
            f"zoompan=z='min(zoom+0.0008,1.05)':d={frames}:s=1080x1920:fps=30,"
            "format=yuv420p"
        )
        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-loop",
                "1",
                "-i",
                str(normalized),
                "-i",
                str(audio_path),
                "-t",
                f"{duration:.3f}",
                "-vf",
                vf,
                "-c:v",
                "libx264",
                "-preset",
                "veryfast",
                "-c:a",
                "aac",
                "-b:a",
                "192k",
                "-shortest",
                str(segment),
            ],
            check=True,
            capture_output=True,
            text=True,
        )
        segment_paths.append(segment)

    concat_file = run_dir / "concat.txt"
    concat_file.write_text(
        "\n".join(f"file '{path.as_posix()}'" for path in segment_paths),
        encoding="utf-8",
    )
    raw_video = run_dir / "final_raw.mp4"
    subprocess.run(
        ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_file), "-c", "copy", str(raw_video)],
        check=True,
        capture_output=True,
        text=True,
    )

    final_video = run_dir / "final.mp4"
    subtitle_path = (run_dir / "subtitles.srt").as_posix().replace(":", "\\:").replace("'", "\\'")
    subtitles_filter = (
        f"subtitles='{subtitle_path}':force_style="
        "'FontName=Microsoft YaHei,FontSize=16,PrimaryColour=&H00FFFFFF,"
        "OutlineColour=&H80000000,BorderStyle=1,Outline=2,Shadow=0,Alignment=2,MarginV=130'"
    )
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-i",
            str(raw_video),
            "-vf",
            subtitles_filter,
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-c:a",
            "copy",
            str(final_video),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    return final_video


def distribute_durations(scenes: list[dict[str, Any]], total_duration: float) -> list[float]:
    weights = []
    for scene in scenes:
        narration = str(scene.get("narration") or "")
        weights.append(max(len(narration), 12))
    weight_sum = sum(weights) or len(scenes)
    durations = [max(total_duration * weight / weight_sum, 1.5) for weight in weights]
    scale = total_duration / sum(durations)
    return [duration * scale for duration in durations]


def build_video_with_full_audio(
    run_dir: Path,
    scenes: list[dict[str, Any]],
    image_paths: list[Path],
    full_audio_path: Path,
) -> Path:
    full_duration = ffprobe_duration(full_audio_path)
    durations = distribute_durations(scenes, full_duration)
    write_srt(scenes, durations, run_dir / "subtitles.srt")

    segment_paths = []
    for index, (image_path, duration) in enumerate(zip(image_paths, durations), start=1):
        normalized = run_dir / "images" / f"scene_{index:02d}_normalized.jpg"
        segment = run_dir / f"segment_{index:02d}.mp4"
        normalize_image(image_path, normalized)
        frames = max(int(duration * 30), 1)
        vf = (
            "scale=1080:1920:force_original_aspect_ratio=increase,"
            "crop=1080:1920,"
            f"zoompan=z='min(zoom+0.0008,1.05)':d={frames}:s=1080x1920:fps=30,"
            "format=yuv420p"
        )
        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-loop",
                "1",
                "-i",
                str(normalized),
                "-t",
                f"{duration:.3f}",
                "-vf",
                vf,
                "-an",
                "-c:v",
                "libx264",
                "-preset",
                "veryfast",
                str(segment),
            ],
            check=True,
            capture_output=True,
            text=True,
        )
        segment_paths.append(segment)

    concat_file = run_dir / "concat.txt"
    concat_file.write_text(
        "\n".join(f"file '{path.as_posix()}'" for path in segment_paths),
        encoding="utf-8",
    )
    raw_video = run_dir / "final_raw.mp4"
    subprocess.run(
        ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_file), "-c", "copy", str(raw_video)],
        check=True,
        capture_output=True,
        text=True,
    )

    final_video = run_dir / "final.mp4"
    subtitle_path = (run_dir / "subtitles.srt").as_posix().replace(":", "\\:").replace("'", "\\'")
    subtitles_filter = (
        f"subtitles='{subtitle_path}':force_style="
        "'FontName=Microsoft YaHei,FontSize=16,PrimaryColour=&H00FFFFFF,"
        "OutlineColour=&H80000000,BorderStyle=1,Outline=2,Shadow=0,Alignment=2,MarginV=130'"
    )
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-i",
            str(raw_video),
            "-i",
            str(full_audio_path),
            "-vf",
            subtitles_filter,
            "-map",
            "0:v:0",
            "-map",
            "1:a:0",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-shortest",
            str(final_video),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    return final_video


def scene_audio_paths(run_dir: Path, scene_count: int) -> list[Path]:
    return [run_dir / "audio" / f"scene_{index:02d}.wav" for index in range(1, scene_count + 1)]


def existing_scene_audio_paths(run_dir: Path, scene_count: int) -> list[Path]:
    paths = scene_audio_paths(run_dir, scene_count)
    return paths if all(path.exists() and path.stat().st_size > 44 for path in paths) else []


def generate_scene_audio_tracks(
    scenes: list[dict[str, Any]],
    run_dir: Path,
    plan: dict[str, Any],
    progress: gr.Progress,
    voice_mode: str = VOICE_MODE_PRESET,
    clone_ref_audio: str | None = None,
    clone_ref_text: str | None = None,
    clone_x_vector_only: bool = False,
) -> list[Path]:
    paths = scene_audio_paths(run_dir, len(scenes))
    speaker = plan.get("speaker", default_speaker())
    language = plan.get("language", "Chinese")
    instruct = plan.get("voice_profile", locked_tts_instruct(speaker, plan.get("tone", default_tone())))
    for index, (scene, output_path) in enumerate(zip(scenes, paths), start=1):
        narration = str(scene.get("narration") or "").strip()
        if not narration:
            raise gr.Error(f"第 {index} 个分镜缺少 narration，无法生成语音。")
        if output_path.exists() and output_path.stat().st_size > 44:
            progress(index / len(scenes), desc=f"分镜语音已存在 {index}/{len(scenes)}")
            continue
        progress(index / len(scenes), desc=f"生成分镜语音 {index}/{len(scenes)}")
        save_tts(
            narration,
            speaker,
            language,
            instruct,
            output_path,
            voice_mode=voice_mode,
            clone_ref_audio=clone_ref_audio,
            clone_ref_text=clone_ref_text,
            clone_x_vector_only=clone_x_vector_only,
        )
    return paths


def check_tts() -> str:
    config = get_config()
    try:
        response = requests.get(f"{config.tts_base_url}/health", timeout=3)
        response.raise_for_status()
        data = response.json()
        loaded = "已加载" if data.get("model_loaded") else "按需加载"
        return (
            "Qwen3-TTS API 已连接。"
            f"设备：{data.get('device', 'unknown')}，模型：{data.get('model_kind') or loaded}。"
        )
    except Exception as exc:
        return f"Qwen3-TTS API 未连接，请先运行 {ROOT / 'start_api_server.bat'}。详情：{exc}"


def parse_storyboard(storyboard_json: str, speaker: str, tone: str) -> dict[str, Any]:
    try:
        plan = validate_plan(safe_json_loads(storyboard_json))
    except Exception as exc:
        raise gr.Error(f"分镜 JSON 无法解析：{exc}") from exc
    return apply_voice(plan, speaker or plan.get("speaker", default_speaker()), tone or plan.get("tone", default_tone()))


def save_run_plan(run_dir: Path, plan: dict[str, Any]) -> None:
    scenes = plan["scenes"]
    (run_dir / "script.json").write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")
    (run_dir / "storyboard.json").write_text(json.dumps({"scenes": scenes}, ensure_ascii=False, indent=2), encoding="utf-8")


def artifact_summary(run_dir: Path, plan: dict[str, Any] | None) -> dict[str, Any]:
    scene_count = len(plan.get("scenes", [])) if plan else 0
    image_paths = [run_dir / "images" / f"scene_{index:02d}.png" for index in range(1, scene_count + 1)]
    missing_images = [path.name for path in image_paths if not path.exists()]
    audio_path = run_dir / "audio" / "narration_full.wav"
    scene_audio = existing_scene_audio_paths(run_dir, scene_count)
    subtitle_path = run_dir / "subtitles.srt"
    video_path = run_dir / "final.mp4"
    return {
        "scene_count": scene_count,
        "images_expected": scene_count,
        "images_ready": len(image_paths) - len(missing_images),
        "missing_images": missing_images,
        "audio_ready": audio_path.exists(),
        "scene_audio_ready": len(scene_audio),
        "scene_audio_expected": scene_count,
        "subtitles_ready": subtitle_path.exists(),
        "video_ready": video_path.exists(),
        "audio_path": str(audio_path) if audio_path.exists() else "",
        "scene_audio_paths": [str(path) for path in scene_audio],
        "subtitles_path": str(subtitle_path) if subtitle_path.exists() else "",
        "video_path": str(video_path) if video_path.exists() else "",
    }


def write_manifest(run_dir: Path, plan: dict[str, Any], stage: str, status: str = "ok", extra: dict[str, Any] | None = None) -> None:
    manifest = {
        "updated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "stage": stage,
        "status": status,
        "title": plan.get("title", ""),
        "speaker": plan.get("speaker", default_speaker()),
        "tone": plan.get("tone", default_tone()),
        "image_style": plan.get("image_style", DEFAULT_IMAGE_STYLE),
        "scene_count": len(plan.get("scenes", [])),
        "artifacts": artifact_summary(run_dir, plan),
    }
    if extra:
        manifest.update(extra)
    (run_dir / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")


def load_project_plan(project_dir: Path) -> dict[str, Any] | None:
    script_path = project_dir / "script.json"
    storyboard_path = project_dir / "storyboard.json"
    source = script_path if script_path.exists() else storyboard_path
    if not source.exists():
        return None
    return validate_plan(safe_json_loads(source.read_text(encoding="utf-8")))


def project_status_text(project_dir: Path) -> str:
    if not project_dir.exists() or not project_dir.is_dir():
        raise gr.Error(f"项目目录不存在：{project_dir}")
    plan = load_project_plan(project_dir)
    manifest_path = project_dir / "manifest.json"
    manifest = {}
    if manifest_path.exists():
        try:
            manifest = safe_json_loads(manifest_path.read_text(encoding="utf-8"))
        except Exception:
            manifest = {"status": "manifest 无法解析"}
    artifacts = artifact_summary(project_dir, plan)
    updated_at = manifest.get("updated_at", "未知")
    lines = [
        f"项目目录：{project_dir}",
        f"标题：{plan.get('title', '未知') if plan else '未找到 script.json/storyboard.json'}",
        f"阶段：{manifest.get('stage', '未知')} / {manifest.get('status', '未知')}",
        f"最近更新：{updated_at}",
        f"分镜：{artifacts['scene_count']}",
        f"图片：{artifacts['images_ready']}/{artifacts['images_expected']}",
        f"整篇口播：{'已生成' if artifacts['audio_ready'] else '缺失'}",
        f"分镜语音：{artifacts['scene_audio_ready']}/{artifacts['scene_audio_expected']}",
        f"字幕：{'已生成' if artifacts['subtitles_ready'] else '缺失'}",
        f"最终视频：{'已生成' if artifacts['video_ready'] else '缺失'}",
    ]
    if artifacts["missing_images"]:
        lines.append("缺失图片：" + ", ".join(artifacts["missing_images"][:8]))
    return "\n".join(lines)


def list_project_choices() -> list[str]:
    if not OUTPUT_ROOT.exists():
        return []
    choices = []
    for path in sorted(OUTPUT_ROOT.iterdir(), key=lambda p: p.stat().st_mtime, reverse=True):
        if not path.is_dir():
            continue
        if path.name.startswith("_"):
            continue
        marker_files = ["script.json", "storyboard.json", "final.mp4", "audio", "images"]
        if any((path / marker).exists() for marker in marker_files):
            choices.append(str(path))
    return choices


def refresh_projects() -> gr.Dropdown:
    choices = list_project_choices()
    return gr.update(choices=choices, value=choices[0] if choices else None)


def load_project(project_dir_text: str) -> tuple[str, str, str | None, str | None, str]:
    if not project_dir_text:
        raise gr.Error("请选择或填写项目目录。")
    project_dir = Path(project_dir_text)
    if not project_dir.exists() or not project_dir.is_dir():
        raise gr.Error(f"项目目录不存在：{project_dir}")

    script_path = project_dir / "script.json"
    storyboard_path = project_dir / "storyboard.json"
    if script_path.exists():
        storyboard_json = script_path.read_text(encoding="utf-8")
    elif storyboard_path.exists():
        storyboard_json = storyboard_path.read_text(encoding="utf-8")
    else:
        raise gr.Error(f"未找到 script.json 或 storyboard.json：{project_dir}")

    audio_path = project_dir / "audio" / "narration_full.wav"
    video_path = project_dir / "final.mp4"
    try:
        preview_text = build_preview(validate_plan(safe_json_loads(storyboard_json)))
    except Exception:
        preview_text = f"已加载项目：{project_dir}"

    result = (
        f"项目已加载。\n"
        f"输出目录：{project_dir}\n"
        f"整篇口播：{audio_path if audio_path.exists() else '未生成'}\n"
        f"最终视频：{video_path if video_path.exists() else '未生成'}\n\n"
        f"{project_status_text(project_dir)}"
    )
    return storyboard_json, str(project_dir), str(audio_path) if audio_path.exists() else "", str(video_path) if video_path.exists() else None, result


def inspect_project(run_dir_text: str) -> str:
    if not run_dir_text:
        raise gr.Error("请先选择或填写输出目录。")
    return project_status_text(Path(run_dir_text))


def export_project_zip(run_dir_text: str) -> tuple[str | None, str]:
    if not run_dir_text:
        raise gr.Error("请先选择或填写输出目录。")
    run_dir = Path(run_dir_text)
    if not run_dir.exists() or not run_dir.is_dir():
        raise gr.Error(f"项目目录不存在：{run_dir}")

    export_dir = OUTPUT_ROOT / "_exports"
    export_dir.mkdir(parents=True, exist_ok=True)
    zip_path = export_dir / f"{run_dir.name}_{time.strftime('%Y%m%d_%H%M%S')}.zip"
    include_files = ["script.json", "storyboard.json", "manifest.json", "subtitles.srt", "final.mp4"]
    include_dirs = ["images", "audio"]
    skipped_prefixes = ("segment_", "final_raw")

    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for file_name in include_files:
            path = run_dir / file_name
            if path.exists() and path.is_file():
                archive.write(path, path.relative_to(run_dir.parent))
        for dir_name in include_dirs:
            folder = run_dir / dir_name
            if not folder.exists():
                continue
            for path in folder.rglob("*"):
                if path.is_file() and not path.name.startswith(skipped_prefixes):
                    archive.write(path, path.relative_to(run_dir.parent))

    size_mb = zip_path.stat().st_size / (1024 * 1024)
    return str(zip_path), f"项目已导出：{zip_path}\n大小：{size_mb:.2f} MB"


def refresh_clone_profiles() -> gr.Dropdown:
    choices = list_clone_voice_profiles()
    return gr.update(choices=choices, value=choices[0] if choices else None)


def save_clone_voice_profile(
    profile_name: str,
    clone_ref_audio: str | None,
    clone_ref_text: str,
    clone_x_vector_only: bool,
) -> tuple[gr.Dropdown, str, str, str | None, str, bool, str]:
    if not clone_ref_audio:
        raise gr.Error("请先上传克隆参考音频。")
    if not clone_x_vector_only and not clone_ref_text.strip():
        raise gr.Error("默认克隆模式需要填写参考音频文本；或勾选 x-vector only。")

    display_name = profile_name.strip() or time.strftime("克隆音色_%Y%m%d_%H%M%S")
    profile_dir = clone_profile_dir(display_name)
    profile_dir.mkdir(parents=True, exist_ok=True)
    source = Path(clone_ref_audio)
    if not source.exists():
        raise gr.Error(f"参考音频不存在：{source}")
    suffix = source.suffix if source.suffix else ".wav"
    saved_audio = profile_dir / f"reference{suffix}"
    shutil.copy2(source, saved_audio)
    manifest = {
        "name": display_name,
        "id": profile_dir.name,
        "created_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "updated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "ref_audio": str(saved_audio),
        "ref_text": clone_ref_text.strip(),
        "x_vector_only": bool(clone_x_vector_only),
    }
    clone_profile_manifest_path(profile_dir).write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    choices = list_clone_voice_profiles()
    status = f"克隆音色版本已保存：{display_name}\n参考音频：{saved_audio}"
    return gr.update(choices=choices, value=display_name), display_name, VOICE_MODE_CLONE, str(saved_audio), manifest["ref_text"], manifest["x_vector_only"], status


def load_clone_voice_profile(profile_name: str) -> tuple[str, str | None, str, bool, str]:
    profile = find_clone_profile(profile_name)
    status = (
        f"已加载克隆音色版本：{profile.get('name', profile_name)}\n"
        f"参考音频：{profile['ref_audio']}\n"
        f"x-vector only：{bool(profile.get('x_vector_only', False))}"
    )
    return (
        VOICE_MODE_CLONE,
        profile["ref_audio"],
        str(profile.get("ref_text") or ""),
        bool(profile.get("x_vector_only", False)),
        status,
    )


def save_storyboard_step(
    storyboard_json: str,
    speaker: str,
    tone: str,
    run_dir_text: str,
) -> tuple[str, str, str, str]:
    plan = parse_storyboard(storyboard_json, speaker, tone)
    run_dir = Path(run_dir_text) if run_dir_text else make_run_dir()
    (run_dir / "images").mkdir(parents=True, exist_ok=True)
    (run_dir / "audio").mkdir(parents=True, exist_ok=True)
    save_run_plan(run_dir, plan)
    write_manifest(run_dir, plan, "storyboard_saved", extra={"project_status": project_status_text(run_dir)})
    pretty = json.dumps(plan, ensure_ascii=False, indent=2)
    result = (
        f"分镜 JSON 已校验并保存。\n"
        f"输出目录：{run_dir}\n"
        f"script.json：{run_dir / 'script.json'}\n"
        f"storyboard.json：{run_dir / 'storyboard.json'}\n\n"
        f"{project_status_text(run_dir)}"
    )
    return pretty, build_preview(plan), result, str(run_dir)


def require_ffmpeg() -> None:
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        raise gr.Error("未找到 ffmpeg/ffprobe，请先安装并加入 PATH。")


def generate_images_step(
    storyboard_json: str,
    speaker: str,
    tone: str,
    run_dir_text: str,
    force_images: bool,
    progress=gr.Progress(track_tqdm=False),
) -> tuple[str, str]:
    plan = parse_storyboard(storyboard_json, speaker, tone)
    config = get_config()
    if not config.api_key:
        raise gr.Error("缺少 CHATGPT2API_API_KEY。请在环境变量或 .env 中配置。")
    run_dir = Path(run_dir_text) if run_dir_text else make_run_dir()
    (run_dir / "images").mkdir(parents=True, exist_ok=True)
    (run_dir / "audio").mkdir(parents=True, exist_ok=True)
    save_run_plan(run_dir, plan)
    write_manifest(run_dir, plan, "images_started")
    scenes = plan["scenes"]
    progress(0.01, desc=f"{'重生成' if force_images else '补齐'} {len(scenes)} 张分镜图")
    generate_scene_images(scenes, run_dir, plan, progress, 0, max(len(scenes), 1), force=force_images)
    write_manifest(run_dir, plan, "images_done", extra={"project_status": project_status_text(run_dir)})
    return f"图片生成完成。\n输出目录：{run_dir}\n图片目录：{run_dir / 'images'}\n\n{project_status_text(run_dir)}", str(run_dir)


def generate_audio_step(
    storyboard_json: str,
    speaker: str,
    tone: str,
    voice_mode: str,
    clone_ref_audio: str | None,
    clone_ref_text: str,
    clone_x_vector_only: bool,
    run_dir_text: str,
    progress=gr.Progress(track_tqdm=False),
) -> tuple[str, str, str | None]:
    plan = parse_storyboard(storyboard_json, speaker, tone)
    tts_status = check_tts()
    if "未连接" in tts_status or "鏈繛鎺" in tts_status:
        raise gr.Error(tts_status)
    run_dir = Path(run_dir_text) if run_dir_text else make_run_dir()
    (run_dir / "audio").mkdir(parents=True, exist_ok=True)
    (run_dir / "images").mkdir(parents=True, exist_ok=True)
    save_run_plan(run_dir, plan)
    write_manifest(run_dir, plan, "audio_started")
    progress(0.05, desc="一次性合成整篇口播")
    full_audio_path = run_dir / "audio" / "narration_full.wav"
    full_narration = "\n".join(str(scene.get("narration") or "").strip() for scene in plan["scenes"] if scene.get("narration"))
    if tts_fallback_to_scenes() and len(full_narration) > tts_full_text_max_chars():
        write_manifest(
            run_dir,
            plan,
            "audio_scene_started",
            status="warning",
            extra={"audio_mode": "scene", "reason": f"文本长度 {len(full_narration)} 超过整篇合成阈值 {tts_full_text_max_chars()}"},
        )
        progress(0.1, desc="文本较长，直接按分镜生成语音")
        scene_paths = generate_scene_audio_tracks(
            plan["scenes"],
            run_dir,
            plan,
            progress,
            voice_mode,
            clone_ref_audio,
            clone_ref_text,
            clone_x_vector_only,
        )
        write_manifest(
            run_dir,
            plan,
            "audio_done",
            status="warning",
            extra={
                "audio_mode": "scene",
                "voice_mode": voice_mode,
                "scene_audio_paths": [str(path) for path in scene_paths],
                "project_status": project_status_text(run_dir),
            },
        )
        result = (
            f"文本较长，已按分镜生成语音。\n"
            f"输出目录：{run_dir}\n"
            f"分镜语音目录：{run_dir / 'audio'}\n\n"
            f"{project_status_text(run_dir)}"
        )
        return result, str(run_dir), str(scene_paths[0]) if scene_paths else None
    try:
        save_tts(
            full_narration,
            plan.get("speaker", default_speaker()),
            plan.get("language", "Chinese"),
            plan.get("voice_profile", locked_tts_instruct(plan.get("speaker", default_speaker()), plan.get("tone", default_tone()))),
            full_audio_path,
            voice_mode=voice_mode,
            clone_ref_audio=clone_ref_audio,
            clone_ref_text=clone_ref_text,
            clone_x_vector_only=clone_x_vector_only,
        )
        write_manifest(run_dir, plan, "audio_done", extra={"audio_path": str(full_audio_path), "audio_mode": "full", "voice_mode": voice_mode, "project_status": project_status_text(run_dir)})
        return f"语音生成完成。\n输出目录：{run_dir}\n整篇口播：{full_audio_path}\n\n{project_status_text(run_dir)}", str(run_dir), str(full_audio_path)
    except Exception as exc:
        if not tts_fallback_to_scenes():
            write_manifest(run_dir, plan, "audio_failed", status="failed", extra={"error": str(exc), "project_status": project_status_text(run_dir)})
            raise gr.Error(f"整篇语音生成失败：{exc}") from exc
        write_manifest(run_dir, plan, "audio_full_failed_scene_fallback", status="warning", extra={"full_audio_error": str(exc)})
        progress(0.1, desc="整篇口播失败，改为按分镜生成语音")
        scene_paths = generate_scene_audio_tracks(
            plan["scenes"],
            run_dir,
            plan,
            progress,
            voice_mode,
            clone_ref_audio,
            clone_ref_text,
            clone_x_vector_only,
        )
        write_manifest(
            run_dir,
            plan,
            "audio_done",
            status="warning",
            extra={
                "audio_mode": "scene",
                "voice_mode": voice_mode,
                "full_audio_error": str(exc),
                "scene_audio_paths": [str(path) for path in scene_paths],
                "project_status": project_status_text(run_dir),
            },
        )
        result = (
            f"整篇语音生成失败，已回退为按分镜语音。\n"
            f"原因：{exc}\n"
            f"输出目录：{run_dir}\n"
            f"分镜语音目录：{run_dir / 'audio'}\n\n"
            f"{project_status_text(run_dir)}"
        )
        return result, str(run_dir), str(scene_paths[0]) if scene_paths else None


def compose_video_step(
    storyboard_json: str,
    speaker: str,
    tone: str,
    run_dir_text: str,
    progress=gr.Progress(track_tqdm=False),
) -> tuple[str, str | None]:
    plan = parse_storyboard(storyboard_json, speaker, tone)
    require_ffmpeg()
    if not run_dir_text:
        raise gr.Error("请先生成图片和语音，或填写已有输出目录。")
    run_dir = Path(run_dir_text)
    scenes = plan["scenes"]
    image_paths = [run_dir / "images" / f"scene_{index:02d}.png" for index in range(1, len(scenes) + 1)]
    missing_images = [str(path) for path in image_paths if not path.exists()]
    if missing_images:
        raise gr.Error("缺少分镜图片，请先生成图片：" + "\n".join(missing_images[:3]))
    full_audio_path = run_dir / "audio" / "narration_full.wav"
    scene_paths = existing_scene_audio_paths(run_dir, len(scenes))
    if not full_audio_path.exists() and not scene_paths:
        raise gr.Error(f"缺少语音，请先生成语音：{full_audio_path} 或 audio/scene_*.wav")
    save_run_plan(run_dir, plan)
    write_manifest(run_dir, plan, "video_started")
    progress(0.5, desc="合成视频")
    if full_audio_path.exists():
        final_video = build_video_with_full_audio(run_dir, scenes, image_paths, full_audio_path)
        audio_mode = "full"
    else:
        final_video = build_video(run_dir, scenes, image_paths, scene_paths)
        audio_mode = "scene"
    write_manifest(run_dir, plan, "video_done", extra={"video_path": str(final_video), "audio_mode": audio_mode, "project_status": project_status_text(run_dir)})
    return f"视频合成完成。\n输出目录：{run_dir}\n视频文件：{final_video}\n\n{project_status_text(run_dir)}", str(final_video)


def preview_speaker_voice(speaker: str, tone: str) -> tuple[str | None, str]:
    selected_speaker = normalize_speaker(speaker)
    selected_tone = tone or default_tone()
    if selected_tone not in TONE_PRESETS:
        selected_tone = default_tone()
    output_path = preview_audio_path(selected_speaker, selected_tone)
    if cached_audio_exists(output_path):
        return str(output_path), f"已使用缓存试听音频：{output_path}"

    tts_status = check_tts()
    if "未连接" in tts_status or "鏈繛鎺" in tts_status:
        raise gr.Error(f"{tts_status}\n当前组合还没有缓存音频：{output_path}")
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)
    save_tts(PREVIEW_TEXT, selected_speaker, "Chinese", locked_tts_instruct(selected_speaker, selected_tone), output_path)
    return str(output_path), f"试听音频已生成并缓存：{output_path}"


def prewarm_preview_voices(progress=gr.Progress(track_tqdm=False)) -> str:
    tts_status = check_tts()
    if "未连接" in tts_status or "鏈繛鎺" in tts_status:
        raise gr.Error(tts_status)

    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)
    pairs = [(speaker, tone) for speaker in SPEAKER_CHOICES for tone in TONE_PRESETS]
    generated = 0
    skipped = 0
    failed: list[str] = []
    for index, (speaker, tone) in enumerate(pairs, start=1):
        output_path = preview_audio_path(speaker, tone)
        progress(index / len(pairs), desc=f"试听音频 {index}/{len(pairs)}：{speaker} / {tone}")
        if cached_audio_exists(output_path):
            skipped += 1
            continue
        try:
            save_tts(PREVIEW_TEXT, speaker, "Chinese", locked_tts_instruct(speaker, tone), output_path)
            generated += 1
        except Exception as exc:
            failed.append(f"{speaker} / {tone}: {exc}")

    lines = [
        f"试听音频预生成完成。",
        f"缓存目录：{PREVIEW_DIR}",
        f"新增：{generated}",
        f"已存在跳过：{skipped}",
        f"失败：{len(failed)}",
    ]
    if failed:
        lines.append("失败组合：" + "\n".join(failed[:10]))
    return "\n".join(lines)


def generate_assets_and_video(
    storyboard_json: str,
    speaker: str,
    tone: str,
    voice_mode: str,
    clone_ref_audio: str | None,
    clone_ref_text: str,
    clone_x_vector_only: bool,
    progress=gr.Progress(track_tqdm=False),
) -> tuple[str, str | None]:
    try:
        plan = validate_plan(safe_json_loads(storyboard_json))
    except Exception as exc:
        raise gr.Error(f"分镜 JSON 无法解析：{exc}") from exc
    apply_voice(plan, speaker or plan.get("speaker", default_speaker()), tone or plan.get("tone", default_tone()))

    config = get_config()
    if not config.api_key:
        raise gr.Error("缺少 CHATGPT2API_API_KEY。请在环境变量或 .env 中配置。")

    tts_status = check_tts()
    if "未连接" in tts_status:
        raise gr.Error(tts_status)
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        raise gr.Error("未找到 ffmpeg/ffprobe，请先安装并加入 PATH。")

    run_dir = make_run_dir()
    scenes = plan["scenes"]
    save_run_plan(run_dir, plan)
    write_manifest(run_dir, plan, "one_click_started")

    total_steps = max(len(scenes) + 2, 1)
    progress(0.01, desc=f"并发生成 {len(scenes)} 张分镜图")
    image_paths = generate_scene_images(scenes, run_dir, plan, progress, 0, total_steps)

    progress((len(scenes) + 1) / total_steps, desc="一次性合成整篇口播，锁定同一声音状态")
    full_audio_path = run_dir / "audio" / "narration_full.wav"
    full_narration = "\n".join(str(scene.get("narration") or "").strip() for scene in scenes if scene.get("narration"))
    audio_mode = "full"
    audio_summary = f"整篇口播：{full_audio_path}"
    if tts_fallback_to_scenes() and len(full_narration) > tts_full_text_max_chars():
        write_manifest(
            run_dir,
            plan,
            "one_click_audio_scene_started",
            status="warning",
            extra={"audio_mode": "scene", "reason": f"文本长度 {len(full_narration)} 超过整篇合成阈值 {tts_full_text_max_chars()}"},
        )
        progress((len(scenes) + 1) / total_steps, desc="文本较长，直接按分镜生成语音")
        scene_paths = generate_scene_audio_tracks(
            scenes,
            run_dir,
            plan,
            progress,
            voice_mode,
            clone_ref_audio,
            clone_ref_text,
            clone_x_vector_only,
        )
        audio_mode = "scene"
        audio_summary = f"分镜语音目录：{run_dir / 'audio'}"
    else:
        try:
            save_tts(
                full_narration,
                plan.get("speaker", default_speaker()),
                plan.get("language", "Chinese"),
                plan.get("voice_profile", locked_tts_instruct(plan.get("speaker", default_speaker()), plan.get("tone", default_tone()))),
                full_audio_path,
                voice_mode=voice_mode,
                clone_ref_audio=clone_ref_audio,
                clone_ref_text=clone_ref_text,
                clone_x_vector_only=clone_x_vector_only,
            )
        except Exception as exc:
            if not tts_fallback_to_scenes():
                write_manifest(run_dir, plan, "one_click_audio_failed", status="failed", extra={"error": str(exc)})
                raise gr.Error(f"整篇语音生成失败：{exc}") from exc
            write_manifest(run_dir, plan, "one_click_full_audio_failed_scene_fallback", status="warning", extra={"full_audio_error": str(exc)})
            progress((len(scenes) + 1) / total_steps, desc="整篇口播失败，改为按分镜生成语音")
            scene_paths = generate_scene_audio_tracks(
                scenes,
                run_dir,
                plan,
                progress,
                voice_mode,
                clone_ref_audio,
                clone_ref_text,
                clone_x_vector_only,
            )
            audio_mode = "scene"
            audio_summary = f"分镜语音目录：{run_dir / 'audio'}\n整篇口播失败原因：{exc}"

    progress(0.98, desc="合成视频")
    if audio_mode == "full":
        final_video = build_video_with_full_audio(run_dir, scenes, image_paths, full_audio_path)
    else:
        final_video = build_video(run_dir, scenes, image_paths, scene_paths)
    write_manifest(run_dir, plan, "one_click_done", extra={"audio_path": str(full_audio_path) if full_audio_path.exists() else "", "audio_mode": audio_mode, "voice_mode": voice_mode, "video_path": str(final_video)})
    summary = (
        f"完成。\n\n"
        f"输出目录：{run_dir}\n"
        f"视频文件：{final_video}\n"
        f"{audio_summary}\n"
        f"说话人：{plan.get('speaker', default_speaker())}\n"
        f"分镜数量：{len(scenes)}\n"
        f"文本模型：gpt-5.5 ({config.text_model})\n"
        f"图片模型：{config.image_model}"
    )
    return summary, str(final_video)


def create_ui() -> gr.Blocks:
    config = get_config()
    with gr.Blocks(title="文章转口播分镜自动成片", theme=gr.themes.Soft()) as demo:
        gr.Markdown("# 文章转口播分镜自动成片")
        gr.Markdown(f"文本模型：gpt-5.5 (`{config.text_model}`) ｜ 图片模型：`{config.image_model}`")

        with gr.Row():
            with gr.Column(scale=1):
                title = gr.Textbox(label="题目", placeholder="输入视频题目", lines=1)
                article = gr.Textbox(label="文章正文 / Markdown", placeholder="粘贴文章正文", lines=16)
                image_style = gr.Dropdown(
                    label="生图风格",
                    choices=list(IMAGE_STYLE_PRESETS.keys()),
                    value=DEFAULT_IMAGE_STYLE,
                )
                speaker = gr.Dropdown(
                    label="说话人",
                    choices=SPEAKER_CHOICES,
                    value=default_speaker(),
                )
                tone = gr.Dropdown(
                    label="整体语气",
                    choices=list(TONE_PRESETS.keys()),
                    value=default_tone(),
                )
                voice_mode = gr.Radio(
                    label="音色模式",
                    choices=VOICE_MODE_CHOICES,
                    value=VOICE_MODE_PRESET,
                )
                clone_ref_audio = gr.Audio(label="克隆参考音频", type="filepath")
                clone_ref_text = gr.Textbox(label="参考音频文本", placeholder="填写参考音频里说的原文。x-vector only 可不填，但克隆质量可能下降。", lines=3)
                clone_x_vector_only = gr.Checkbox(label="克隆仅使用声纹 embedding", value=False)
                clone_profile_name = gr.Textbox(label="克隆音色版本名", placeholder="例如：新闻播报男声 A", lines=1)
                clone_profile_select = gr.Dropdown(
                    label="已保存克隆音色",
                    choices=list_clone_voice_profiles(),
                    value=list_clone_voice_profiles()[0] if list_clone_voice_profiles() else None,
                    allow_custom_value=True,
                )
                with gr.Row():
                    save_clone_profile_btn = gr.Button("保存克隆音色版本", variant="secondary")
                    refresh_clone_profile_btn = gr.Button("刷新克隆音色", variant="secondary")
                    load_clone_profile_btn = gr.Button("加载克隆音色", variant="secondary")
                clone_profile_status = gr.Textbox(label="克隆音色状态", interactive=False)
                preview_voice_btn = gr.Button("试听说话人/语气", variant="secondary")
                prewarm_preview_btn = gr.Button("预生成全部试听音频", variant="secondary")
                preview_audio = gr.Audio(label="试听音频", type="filepath")
                preview_status = gr.Textbox(label="试听状态", interactive=False)
                generate_btn = gr.Button("生成口播文稿和分镜", variant="primary")
                tts_status = gr.Textbox(label="本地 TTS 状态", value=check_tts, interactive=False)
            with gr.Column(scale=1):
                project_select = gr.Dropdown(
                    label="历史项目",
                    choices=list_project_choices(),
                    value=list_project_choices()[0] if list_project_choices() else None,
                    allow_custom_value=True,
                )
                with gr.Row():
                    refresh_projects_btn = gr.Button("刷新项目", variant="secondary")
                    load_project_btn = gr.Button("加载项目", variant="secondary")
                    inspect_project_btn = gr.Button("检查状态", variant="secondary")
                export_project_btn = gr.Button("导出项目 ZIP", variant="secondary")
                export_file = gr.File(label="导出文件")
                preview = gr.Markdown(label="预览")

        storyboard = gr.Code(label="可编辑分镜 JSON", language="json", lines=24)
        run_dir_state = gr.Textbox(label="输出目录", interactive=True)
        audio_path_state = gr.Textbox(label="整篇口播路径", interactive=False)
        force_images = gr.Checkbox(label="重生成全部图片", value=False)
        save_storyboard_btn = gr.Button("保存/校验分镜 JSON", variant="secondary")
        with gr.Row():
            images_btn = gr.Button("1. 生成图片", variant="secondary")
            audio_btn = gr.Button("2. 生成语音", variant="secondary")
            compose_btn = gr.Button("3. 合成视频", variant="primary")
        render_btn = gr.Button("一键生成图片、语音并自动成片", variant="primary")
        result = gr.Textbox(label="生成结果", lines=8, interactive=False)
        video = gr.Video(label="最终视频")

        preview_voice_btn.click(preview_speaker_voice, inputs=[speaker, tone], outputs=[preview_audio, preview_status])
        prewarm_preview_btn.click(prewarm_preview_voices, outputs=[preview_status])
        save_clone_profile_btn.click(
            save_clone_voice_profile,
            inputs=[clone_profile_name, clone_ref_audio, clone_ref_text, clone_x_vector_only],
            outputs=[clone_profile_select, clone_profile_name, voice_mode, clone_ref_audio, clone_ref_text, clone_x_vector_only, clone_profile_status],
        )
        refresh_clone_profile_btn.click(refresh_clone_profiles, outputs=[clone_profile_select])
        load_clone_profile_btn.click(
            load_clone_voice_profile,
            inputs=[clone_profile_select],
            outputs=[voice_mode, clone_ref_audio, clone_ref_text, clone_x_vector_only, clone_profile_status],
        )
        generate_btn.click(generate_script, inputs=[title, article, image_style, speaker, tone], outputs=[storyboard, preview])
        save_storyboard_btn.click(save_storyboard_step, inputs=[storyboard, speaker, tone, run_dir_state], outputs=[storyboard, preview, result, run_dir_state])
        images_btn.click(generate_images_step, inputs=[storyboard, speaker, tone, run_dir_state, force_images], outputs=[result, run_dir_state])
        audio_btn.click(generate_audio_step, inputs=[storyboard, speaker, tone, voice_mode, clone_ref_audio, clone_ref_text, clone_x_vector_only, run_dir_state], outputs=[result, run_dir_state, audio_path_state])
        compose_btn.click(compose_video_step, inputs=[storyboard, speaker, tone, run_dir_state], outputs=[result, video])
        render_btn.click(generate_assets_and_video, inputs=[storyboard, speaker, tone, voice_mode, clone_ref_audio, clone_ref_text, clone_x_vector_only], outputs=[result, video])
        refresh_projects_btn.click(refresh_projects, outputs=[project_select])
        load_project_btn.click(load_project, inputs=[project_select], outputs=[storyboard, run_dir_state, audio_path_state, video, result])
        inspect_project_btn.click(inspect_project, inputs=[run_dir_state], outputs=[result])
        export_project_btn.click(export_project_zip, inputs=[run_dir_state], outputs=[export_file, result])

    return demo


def main() -> None:
    app = create_ui()
    host = os.getenv("WORKFLOW_HOST", "0.0.0.0")
    port = int(os.getenv("WORKFLOW_PORT", "7860"))
    app.launch(server_name=host, server_port=port, share=False)


if __name__ == "__main__":
    main()

