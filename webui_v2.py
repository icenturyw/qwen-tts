import os
import torch
import gradio as gr
import soundfile as sf
import numpy as np
from qwen_tts import Qwen3TTSModel
import gc
import logging
from modelscope import snapshot_download

# 强制设置国内镜像环境变量
os.environ["HF_ENDPOINT"] = "https://hf-mirror.com"
os.environ["MODELSCOPE_CACHE"] = os.path.join(os.path.dirname(os.path.abspath(__file__)), "models")
# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# 模型映射
MODELS = {
    "定制化语音 1.7B (推荐)": "Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice",
    "定制化语音 0.6B (精简版)": "Qwen/Qwen3-TTS-12Hz-0.6B-CustomVoice",
    "语音设计 1.7B": "Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign",
    "基础版 1.7B (语音克隆)": "Qwen/Qwen3-TTS-12Hz-1.7B-Base",
    "基础版 0.6B (语音克隆 - 精简版)": "Qwen/Qwen3-TTS-12Hz-0.6B-Base"
}

LOCAL_MODELS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "models")
PREVIEWS_CACHE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "previews")
os.makedirs(PREVIEWS_CACHE_DIR, exist_ok=True)

def get_model_path(model_id):
    name = model_id.split("/")[-1]
    local_path = os.path.join(LOCAL_MODELS_DIR, name)
    
    if os.path.exists(local_path) and any(f.endswith('.safetensors') or f.endswith('.bin') for f in os.listdir(local_path)):
        logger.info(f"使用本地模型路径: {local_path}")
        return local_path
    
    logger.info(f"模型 {name} 不在本地或不完整，尝试通过 ModelScope 下载...")
    try:
        # 自动下载到 models 目录
        downloaded_path = snapshot_download(model_id, local_dir=local_path)
        logger.info(f"ModelScope 下载成功: {downloaded_path}")
        return downloaded_path
    except Exception as e:
        logger.error(f"ModelScope 下载失败: {str(e)}，将尝试直接从模型名加载...")
        return model_id

class ModelManager:
    def __init__(self):
        self.model = None
        self.current_model_name = None
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.dtype = torch.bfloat16 if torch.cuda.is_available() else torch.float32
        self.preview_cache = {} # {(model_name, speaker): (sr, wav)}

    def load_model(self, model_display_name, device_type, use_flash_attn):
        if self.current_model_name == model_display_name and self.model is not None and self.device == device_type.lower():
            return f"模型 {model_display_name} 已在 {device_type} 上加载。"

        # 卸载旧模型
        if self.model is not None:
            logger.info("卸载旧模型...")
            del self.model
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
            self.preview_cache = {} # 切换模型时清除预览波形缓存
            gc.collect()

        model_id = MODELS[model_display_name]
        
        # 预先检查并下载 Tokenizer (是所有模型的基础)
        tokenizer_id = "Qwen/Qwen3-TTS-Tokenizer-12Hz"
        get_model_path(tokenizer_id)
        
        model_path = get_model_path(model_id)
        
        attn_impl = "flash_attention_2" if use_flash_attn and self.device == "cuda" else "sdpa"
        if not use_flash_attn:
            attn_impl = "eager" # Classic implementation

        logger.info(f"正在加载模型 {model_display_name} 到 {self.device} (FlashAttn: {use_flash_attn})...")
        try:
            self.model = Qwen3TTSModel.from_pretrained(
                model_path,
                device_map=self.device if self.device == "cuda" else "cpu",
                dtype=self.dtype,
                attn_implementation=attn_impl,
                trust_remote_code=True
            )
            self.current_model_name = model_display_name
            logger.info("模型加载成功！")
            
            # 获取支持的说话人
            speakers = []
            if "CustomVoice" in model_id:
                try:
                    speakers = self.model.get_supported_speakers()
                except:
                    speakers = ["Vivian", "Ryan"]
            
            return f"✅ 成功加载模型: {model_display_name} ({device_type})", gr.update(choices=speakers, value=speakers[0] if speakers else None)
        except Exception as e:
            logger.error(f"模型加载失败: {str(e)}")
            return f"❌ 模型加载失败: {str(e)}", gr.update()

    def generate(self, model_name, text, lang, speaker, instruct, ref_audio, ref_text, xvec_only=False):
        if self.model is None or self.current_model_name != model_name:
            return None, "请先加载对应的模型！"

        try:
            model_id = MODELS[model_name]
            if "CustomVoice" in model_id:
                wavs, sr = self.model.generate_custom_voice(
                    text=text,
                    language=lang,
                    speaker=speaker,
                    instruct=instruct if instruct else None
                )
            elif "VoiceDesign" in model_id:
                wavs, sr = self.model.generate_voice_design(
                    text=text,
                    language=lang,
                    instruct=instruct
                )
            elif "Base" in model_id:
                if not xvec_only and (ref_text is None or ref_text.strip() == ""):
                    return None, "❌ 错误: 在克隆模式下，如果不勾选'仅使用声学向量'，则必须输入'参考音频文本'以获得最佳效果。"
                
                wavs, sr = self.model.generate_voice_clone(
                    text=text,
                    language=lang,
                    ref_audio=ref_audio,
                    ref_text=ref_text,
                    x_vector_only_mode=xvec_only
                )
            else:
                return None, "不支持的模型类型"

            # 返回第一个生成的音频
            return (sr, wavs[0]), "生成成功！"
        except Exception as e:
            logger.error(f"语音生成失败: {str(e)}")
            return None, f"生成失败: {str(e)}"

    def preview_speaker(self, model_display_name, speaker):
        if self.model is None or self.current_model_name != model_display_name:
            return None, "请先加载对应的模型！"
        
        # 生成持久化缓存文件名
        safe_model_name = model_display_name.replace(" ", "_").replace("(", "").replace(")", "").replace("/", "_")
        cache_filename = f"preview_{safe_model_name}_{speaker}.wav"
        cache_path = os.path.join(PREVIEWS_CACHE_DIR, cache_filename)

        # 1. 检查磁盘缓存
        if os.path.exists(cache_path):
            logger.info(f"使用磁盘缓存试听: {speaker}")
            try:
                audio, sr = sf.read(cache_path)
                return (sr, audio), f"正在试听 (来自本地缓存): {speaker}"
            except Exception as e:
                logger.warning(f"读取本地缓存失败: {e}，将重新生成")

        # 2. 确定试听文本
        preview_text = "你好，我是 Qwen 三合成语音，很高兴为您服务。"
        if any(c in speaker.lower() for c in ["vivian", "ryan", "aiden", "eric", "dylan"]):
            preview_text = "Hello, I am Qwen3 TTS. Nice to meet you."
            
        logger.info(f"正在生成试听并保存到本地: {speaker}")
        try:
            wavs, sr = self.model.generate_custom_voice(
                text=preview_text,
                language="Auto",
                speaker=speaker,
                instruct=None
            )
            audio_data = (sr, wavs[0])
            
            # 3. 写入磁盘缓存
            sf.write(cache_path, wavs[0], sr)
            
            return audio_data, f"正在试听: {speaker} (已保存到本地)"
        except Exception as e:
            logger.error(f"试听生成失败: {str(e)}")
            return None, f"试听失败: {str(e)}"

manager = ModelManager()

def create_ui():
    with gr.Blocks(title="Qwen3-TTS Web UI v2", theme=gr.themes.Soft()) as demo:
        gr.Markdown("# 🎙️ Qwen3-TTS 多功能 Web UI")
        
        with gr.Row():
            with gr.Column(scale=2):
                model_select = gr.Dropdown(
                    label="选择模型 (Model Selection)", 
                    choices=list(MODELS.keys()), 
                    value="定制化语音 1.7B (推荐)"
                )
            with gr.Column(scale=1):
                device_select = gr.Radio(
                    label="运行设备 (Device)", 
                    choices=["CUDA", "CPU"], 
                    value="CUDA" if torch.cuda.is_available() else "CPU"
                )
            with gr.Column(scale=1):
                flash_attn_checkbox = gr.Checkbox(label="启用 FlashAttention (需安装且仅限GPU)", value=False)
            with gr.Column(scale=1):
                load_btn = gr.Button("🚀 加载模型", variant="primary")
        
        status_msg = gr.Markdown("状态: 等待加载模型...")

        with gr.Tabs() as tabs:
            # --- Custom Voice Tab ---
            with gr.TabItem("定制化语音 (CustomVoice)", id="custom"):
                with gr.Row():
                    with gr.Column():
                        cv_text = gr.Textbox(label="输入文本", placeholder="输入想要转语音的文字...", lines=3)
                        cv_lang = gr.Dropdown(label="语言", choices=["Auto", "Chinese", "English", "Japanese", "Korean", "German", "French", "Russian", "Spanish", "Italian"], value="Auto")
                        cv_speaker = gr.Dropdown(label="说话人 (加载模型后更新)", choices=["Vivian", "Ryan"], value="Vivian")
                        cv_preview_btn = gr.Button("🎧 选定说话人试听", variant="secondary")
                        cv_instruct = gr.Textbox(label="情感/语气指令 (可选)", placeholder="例如: 用特别愤怒的语气说 / Very happy and excited.")
                        cv_btn = gr.Button("开始合成", variant="primary")
                    with gr.Column():
                        cv_audio = gr.Audio(label="输出结果")
                        cv_status = gr.Textbox(label="生成状态", interactive=False)
                        cv_preview_audio = gr.Audio(label="说话人试听 (Preview)", visible=False)

            # --- Voice Design Tab ---
            with gr.TabItem("语音设计 (VoiceDesign)", id="design"):
                with gr.Row():
                    with gr.Column():
                        vd_text = gr.Textbox(label="输入文本", placeholder="输入想要转语音的文字...", lines=3)
                        vd_lang = gr.Dropdown(label="语言", choices=["Chinese", "English", "Japanese", "Korean", "German", "French", "Russian", "Spanish", "Italian"], value="Chinese")
                        vd_instruct = gr.Textbox(label="声音描述指令", placeholder="例如: 体现撒娇稚嫩的萝莉女声，音调偏高且起伏明显...")
                        vd_btn = gr.Button("开始生成声音并合成", variant="primary")
                    with gr.Column():
                        vd_audio = gr.Audio(label="输出结果")
                        vd_status = gr.Textbox(label="生成状态", interactive=False)

            # --- Voice Clone Tab ---
            with gr.TabItem("语音克隆 (VoiceClone)", id="clone"):
                with gr.Row():
                    with gr.Column():
                        vc_text = gr.Textbox(label="输入待合成文本", placeholder="输入想要合成的文字...", lines=3)
                        vc_lang = gr.Dropdown(label="语言", choices=["Auto", "Chinese", "English", "Japanese", "Korean", "German", "French", "Russian", "Spanish", "Italian"], value="Auto")
                        vc_ref_audio = gr.Audio(label="参考音频 (上传或录制)", type="filepath")
                        vc_ref_text = gr.Textbox(label="参考音频文本 (ICL 模式必填)", placeholder="输入参考音频中所说的文字内容，这能显著提高克隆相似度")
                        vc_xvec = gr.Checkbox(label="仅使用声学向量 (无需参考文本，但质量较低)", value=False)
                        vc_btn = gr.Button("开始克隆合成", variant="primary")
                    with gr.Column():
                        vc_audio = gr.Audio(label="输出结果")
                        vc_status = gr.Textbox(label="生成状态", interactive=False)

        # 逻辑绑定
        load_btn.click(
            manager.load_model, 
            inputs=[model_select, device_select, flash_attn_checkbox], 
            outputs=[status_msg, cv_speaker]
        )

        cv_preview_btn.click(
            manager.preview_speaker,
            inputs=[model_select, cv_speaker],
            outputs=[cv_preview_audio, cv_status]
        ).then(
            lambda: gr.update(visible=True),
            outputs=[cv_preview_audio]
        )

        cv_btn.click(
            manager.generate,
            inputs=[model_select, cv_text, cv_lang, cv_speaker, cv_instruct, gr.State(None), gr.State(None)],
            outputs=[cv_audio, cv_status]
        )

        vd_btn.click(
            manager.generate,
            inputs=[model_select, vd_text, vd_lang, gr.State(None), vd_instruct, gr.State(None), gr.State(None)],
            outputs=[vd_audio, vd_status]
        )

        vc_btn.click(
            manager.generate,
            inputs=[model_select, vc_text, vc_lang, gr.State(None), gr.State(None), vc_ref_audio, vc_ref_text, vc_xvec],
            outputs=[vc_audio, vc_status]
        )

    return demo

if __name__ == "__main__":
    ui = create_ui()
    ui.launch(
        server_name="0.0.0.0", 
        server_port=8000, 
        share=False
    )
