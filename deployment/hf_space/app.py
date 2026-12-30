"""Hugging Face Spaces (100% Free Gradio SDK) entrypoint mounting PronunAI v2.0 FastAPI."""

from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC_DIR = ROOT / "src"
for p in (str(ROOT), str(SRC_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

# Defaults tailored for Free CPU Basic (16 GB RAM)
os.environ.setdefault("DEVICE", "cpu")
os.environ.setdefault("ALLOW_CPU", "1")
os.environ.setdefault("PRONUNCIATION_MODEL_RUN", "stage2_w2v2_tstcc_rnc_v2")
os.environ.setdefault("FALLBACK_MODEL_RUN", "stage1_supervised_bigru_cccmse")
os.environ.setdefault("MAX_CONCURRENT_INFERENCE", "2")
os.environ.setdefault("MAX_UPLOAD_MB", "10")
os.environ.setdefault("RATE_LIMIT_PER_MIN", "20")
os.environ.setdefault("ENABLE_VAD_CHUNKING", "1")
os.environ.setdefault("TORCH_HOME", "/tmp/torch_cache")
os.environ.setdefault("HF_HOME", "/tmp/hf_cache")
(ROOT / "data" / "cache" / "torch_hub").mkdir(parents=True, exist_ok=True)

import gradio as gr
import uvicorn

try:
    import spaces  # Pre-installed on Hugging Face ZeroGPU Spaces

    gpu_decorator = spaces.GPU
except ImportError:
    def gpu_decorator(fn):  # type: ignore[misc]
        return fn

from deployment.api.app import app as fastapi_app, get_predictor


@gpu_decorator
def _quick_test(audio_path: str | None, reference_text: str) -> dict:
    if not audio_path:
        return {"error": "Please upload or record a short English audio clip."}
    predictor = get_predictor(os.environ.get("PRONUNCIATION_MODEL_RUN", "stage2_w2v2_tstcc_rnc_v2"))
    return predictor.predict(audio_path=audio_path, reference_text=reference_text or None, reference_source="user")


demo = gr.Interface(
    fn=_quick_test,
    inputs=[
        gr.Audio(sources=["microphone", "upload"], type="filepath", label="English Audio (16 kHz)"),
        gr.Textbox(label="Reference Sentence (Optional)", placeholder="Leave blank for Free Speech mode"),
    ],
    outputs=gr.JSON(label="Pronunciation Assessment Output"),
    title="PronunAI v2.0 — Quick Backend Test (FastAPI is live at /api/health & /api/predict)",
)

# Mount Gradio under /gradio while preserving FastAPI routes at /, /api/health, /api/predict
app = gr.mount_gradio_app(fastapi_app, demo, path="/gradio")

if __name__ == "__main__":
    # ZeroGPU uses PORT=7861 internally; always bind Hugging Face Space's public port 7860
    port = int(os.environ.get("GRADIO_SERVER_PORT", "7860"))
    uvicorn.run(app, host="0.0.0.0", port=port)
