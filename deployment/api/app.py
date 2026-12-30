"""Production-ready FastAPI backend for English Pronunciation Assessment (v2.0)."""

from __future__ import annotations

import asyncio
import os
import re
import tempfile
from pathlib import Path
from typing import Any

import soundfile as sf
from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from deployment.api.security import (
    SlidingWindowRateLimiter,
    client_rate_limit_key,
    is_auth_required,
    verify_api_auth,
)
from pronunciation.inference import (
    PronunciationPredictor,
    aggregate_session_results,
    interpret_scores,
    split_waveform_vad,
)
from pronunciation.inference.quality import inspect_audio_quality
from pronunciation.preprocessing.audio import AudioLoadError, load_and_validate_audio
from pronunciation.utils.device import get_device_info


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_RUN = os.environ.get("PRONUNCIATION_MODEL_RUN", "stage2_w2v2_tstcc_rnc_v2")
FALLBACK_RUN = os.environ.get("FALLBACK_MODEL_RUN", "stage1_supervised_bigru_cccmse")
DEVICE_NAME = os.environ.get("DEVICE", "cuda")
ALLOW_CPU = os.environ.get("ALLOW_CPU", "0") == "1"

SUPPORTED_RUNS = (
    "stage2_w2v2_tstcc_rnc_v2",
    "stage2_w2v2_tstcc_finetune",
    "stage2_w2v2_supervised_fusion",
    "stage1_supervised_bigru_cccmse",
    "stage1_tstcc_bigru_cccmse",
    "tstcc_finetune_mse",
    "cnn_bigru_baseline",
)


def _env_int(name: str, default: int) -> int:
    try:
        return int(os.environ.get(name, str(default)))
    except ValueError:
        return default


def _env_float(name: str, default: float) -> float:
    try:
        return float(os.environ.get(name, str(default)))
    except ValueError:
        return default


def _env_bool(name: str, default: bool) -> bool:
    raw = os.environ.get(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes"}


def _allowed_origins() -> list[str]:
    raw = os.environ.get("ALLOWED_ORIGINS", "*").strip()
    if not raw or raw == "*":
        return ["*"]
    return [o.strip() for o in raw.split(",") if o.strip()]


app = FastAPI(
    title="English Pronunciation Assessment API (SpeechOcean762 + TS-TCC)",
    version="2.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=_allowed_origins(),
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

_PREDICTOR_CACHE: dict[str, PronunciationPredictor] = {}
_RATE_LIMITER = SlidingWindowRateLimiter(window_sec=60.0)
_LOOP_SEMAPHORES: dict[tuple[int, int], asyncio.Semaphore] = {}


def _get_inference_semaphore() -> asyncio.Semaphore:
    """Return an asyncio.Semaphore bound to the active event loop."""
    limit = max(1, _env_int("MAX_CONCURRENT_INFERENCE", 2))
    loop = asyncio.get_running_loop()
    key = (id(loop), limit)
    sem = _LOOP_SEMAPHORES.get(key)
    if sem is None:
        # Keep dict bounded if tests spin up many event loops
        if len(_LOOP_SEMAPHORES) > 16:
            _LOOP_SEMAPHORES.clear()
        sem = asyncio.Semaphore(limit)
        _LOOP_SEMAPHORES[key] = sem
    return sem


def _enforce_rate_limit(request: Request, auth: Any) -> None:
    limit = _env_int("RATE_LIMIT_PER_MIN", 20)
    caller_key = client_rate_limit_key(request, auth)
    allowed, _, retry_after = _RATE_LIMITER.check(caller_key, max_requests=limit)
    if not allowed:
        raise HTTPException(
            status_code=429,
            detail=f"Rate limit exceeded ({limit} requests/minute). Please retry in {retry_after}s.",
            headers={"Retry-After": str(int(max(1, round(retry_after))))},
        )


def _enforce_upload_size(raw_bytes: bytes, label: str = "Uploaded audio file") -> None:
    if not raw_bytes:
        raise HTTPException(status_code=400, detail=f"{label} is empty.")
    max_mb = max(0.1, _env_float("MAX_UPLOAD_MB", 10.0))
    max_bytes = int(max_mb * 1024 * 1024)
    if len(raw_bytes) > max_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"{label} exceeds the {max_mb:g} MB size limit ({len(raw_bytes) / (1024 * 1024):.2f} MB received).",
        )


def _normalize_words(text: str) -> list[str]:
    return re.findall(r"[a-zA-Z']+", text.lower())


def _lcs_word_coverage(reference_text: str, hypothesis_text: str) -> float:
    ref = _normalize_words(reference_text)
    hyp = _normalize_words(hypothesis_text)
    if not ref:
        return 1.0
    if not hyp:
        return 0.0
    dp = [0] * (len(hyp) + 1)
    for rw in ref:
        prev = 0
        for j, hw in enumerate(hyp, start=1):
            temp = dp[j]
            if rw == hw:
                dp[j] = prev + 1
            else:
                dp[j] = max(dp[j], dp[j - 1])
            prev = temp
    return dp[-1] / float(len(ref))


def _predict_single_or_chunked(
    predictor: PronunciationPredictor,
    audio_path: Path,
    reference_text: str | None,
    enable_chunking: bool,
) -> dict[str, Any]:
    """Run prediction, automatically splitting long recordings (> VAD_MAX_CHUNK_SEC) via VAD."""
    raw_wf, raw_info = load_and_validate_audio(
        audio_path,
        target_sr=16000,
        mono=True,
        peak_normalize=False,
    )
    duration_sec = float(raw_info["duration_sec"])
    max_dur = _env_float("MAX_AUDIO_DURATION_SEC", 120.0)
    if duration_sec > max_dur + 0.25:
        raise HTTPException(
            status_code=400,
            detail=f"Audio duration ({duration_sec:.1f}s) exceeds maximum allowed {max_dur:g}s.",
        )

    max_chunk_sec = _env_float("VAD_MAX_CHUNK_SEC", 10.0)
    should_chunk = enable_chunking and _env_bool("ENABLE_VAD_CHUNKING", True) and duration_sec > max_chunk_sec

    if not should_chunk:
        result = predictor.predict(
            audio_path=audio_path,
            reference_text=reference_text,
            reference_source="user",
        )
        result["duration_sec"] = round(duration_sec, 3)
        result["chunked"] = False
        result["chunk_count"] = 1
        return result

    chunks = split_waveform_vad(raw_wf, sample_rate=16000, max_chunk_sec=max_chunk_sec)
    chunk_results: list[dict[str, Any]] = []
    chunk_summaries: list[dict[str, Any]] = []

    for idx, chunk in enumerate(chunks):
        chunk_tmp: Path | None = None
        try:
            with tempfile.NamedTemporaryFile(delete=False, suffix=f"_chunk{idx}.wav") as tmp:
                chunk_tmp = Path(tmp.name)
            sf.write(str(chunk_tmp), chunk.waveform.numpy(), 16000, subtype="PCM_16")
            # Evaluate each slice independently without full reference text so completeness
            # is not penalized for words spoken in other slices.
            res = predictor.predict(
                audio_path=chunk_tmp,
                reference_text=None,
                reference_source="none",
            )
            chunk_results.append(res)
            chunk_summaries.append(
                {
                    "chunk_index": idx,
                    "start_sec": chunk.start_sec,
                    "end_sec": chunk.end_sec,
                    "duration_sec": chunk.duration_sec,
                    "asr_transcript": res.get("asr_transcript"),
                    "scores": res["scores"],
                }
            )
        finally:
            if chunk_tmp is not None and chunk_tmp.exists():
                chunk_tmp.unlink(missing_ok=True)

    aggregated = aggregate_session_results(chunk_results)
    avg_scores = dict(aggregated["average_scores"])
    ref_clean = reference_text.strip() if reference_text else ""
    has_ref = bool(ref_clean)

    transcripts = [str(r.get("asr_transcript") or "").strip() for r in chunk_results if r.get("asr_transcript")]
    full_transcript = " ".join(t for t in transcripts if t).strip() or None

    if has_ref and full_transcript is not None:
        coverage = _lcs_word_coverage(ref_clean, full_transcript)
        avg_scores["completeness"] = round(max(0.0, min(10.0, 10.0 * coverage)), 2)

    rubric = interpret_scores(avg_scores, has_reference_text=has_ref)
    quality = inspect_audio_quality(
        raw_wf,
        sample_rate=16000,
        raw_peak=float(raw_info["raw_peak"]),
        raw_rms=float(raw_info["raw_rms"]),
    )
    asr_words = full_transcript.split() if full_transcript else []
    wpm = round(len(asr_words) * 60.0 / max(0.1, duration_sec), 1) if full_transcript is not None else None

    return {
        "model_run": predictor.run_name,
        "architecture": predictor.arch,
        "device": str(predictor.device),
        "has_reference_text": has_ref,
        "reference_text_source": "user" if has_ref else "none",
        "reference_text": ref_clean if has_ref else None,
        "asr_transcript": full_transcript,
        "speaking_rate_wpm": wpm,
        "was_truncated": False,
        "duration_sec": round(duration_sec, 3),
        "chunked": True,
        "chunk_count": len(chunks),
        "chunks": chunk_summaries,
        "scores": avg_scores,
        "raw_neural_completeness": aggregated["average_scores"]["completeness"],
        "assessment": rubric,
        "quality_gate": quality,
        "alignment": None,
    }


@app.get("/", include_in_schema=False)
def serve_frontend() -> FileResponse:
    html_path = PROJECT_ROOT / "source.html"
    if not html_path.exists():
        raise HTTPException(status_code=404, detail="source.html not found.")
    return FileResponse(html_path, media_type="text/html")


def get_predictor(run_name: str = DEFAULT_RUN) -> PronunciationPredictor:
    if run_name not in _PREDICTOR_CACHE:
        ckpt = PROJECT_ROOT / "experiments" / "checkpoints" / run_name / "ckp_best.pt"
        if not ckpt.exists():
            raise HTTPException(status_code=404, detail=f"Model run '{run_name}' checkpoint not found.")
        _PREDICTOR_CACHE[run_name] = PronunciationPredictor(
            project_root=PROJECT_ROOT,
            run_name=run_name,
            device=DEVICE_NAME,
            require_cuda=not ALLOW_CPU,
        )
    return _PREDICTOR_CACHE[run_name]


@app.get("/api/health")
def health_check() -> dict[str, Any]:
    available = [
        r for r in SUPPORTED_RUNS if (PROJECT_ROOT / "experiments" / "checkpoints" / r / "ckp_best.pt").exists()
    ]
    return {
        "status": "ok",
        "version": app.version,
        "default_model_run": DEFAULT_RUN,
        "fallback_model_run": FALLBACK_RUN,
        "available_models": available,
        "loaded_models": list(_PREDICTOR_CACHE.keys()),
        "device_info": get_device_info(),
        "production_limits": {
            "max_upload_mb": _env_float("MAX_UPLOAD_MB", 10.0),
            "max_audio_duration_sec": _env_float("MAX_AUDIO_DURATION_SEC", 120.0),
            "max_concurrent_inference": max(1, _env_int("MAX_CONCURRENT_INFERENCE", 2)),
            "rate_limit_per_min": _env_int("RATE_LIMIT_PER_MIN", 20),
            "auth_required": is_auth_required(),
            "vad_chunking_enabled": _env_bool("ENABLE_VAD_CHUNKING", True),
            "vad_max_chunk_sec": _env_float("VAD_MAX_CHUNK_SEC", 10.0),
        },
    }


@app.post("/api/predict")
async def predict_endpoint(
    request: Request,
    file: UploadFile = File(...),
    reference_text: str | None = Form(default=None),
    model_run: str = Form(default=DEFAULT_RUN),
    enable_chunking: bool = Form(default=True),
) -> dict[str, Any]:
    auth = verify_api_auth(request)
    _enforce_rate_limit(request, auth)

    raw_bytes = await file.read()
    _enforce_upload_size(raw_bytes, "Uploaded audio file")

    predictor = get_predictor(model_run)
    suffix = Path(file.filename or "upload.wav").suffix or ".wav"
    tmp_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            tmp.write(raw_bytes)
            tmp_path = Path(tmp.name)
        sem = _get_inference_semaphore()
        async with sem:
            result = await asyncio.to_thread(
                _predict_single_or_chunked,
                predictor,
                tmp_path,
                reference_text,
                enable_chunking,
            )
        result["file_name"] = Path(file.filename or "upload.wav").name
        return result
    except AudioLoadError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    finally:
        if tmp_path is not None and tmp_path.exists():
            tmp_path.unlink(missing_ok=True)


@app.post("/api/predict-session")
async def predict_session_endpoint(
    request: Request,
    files: list[UploadFile] = File(...),
    reference_texts: list[str] | None = Form(default=None),
    model_run: str = Form(default=DEFAULT_RUN),
    enable_chunking: bool = Form(default=True),
) -> dict[str, Any]:
    auth = verify_api_auth(request)
    _enforce_rate_limit(request, auth)

    if not files:
        raise HTTPException(status_code=400, detail="At least one audio file is required.")
    predictor = get_predictor(model_run)
    refs = reference_texts or []
    results = []
    sem = _get_inference_semaphore()

    for idx, up in enumerate(files):
        raw_bytes = await up.read()
        _enforce_upload_size(raw_bytes, f"Uploaded file #{idx + 1}")
        ref = refs[idx] if idx < len(refs) else None
        suffix = Path(up.filename or f"utt_{idx + 1}.wav").suffix or ".wav"
        tmp_path: Path | None = None
        try:
            with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
                tmp.write(raw_bytes)
                tmp_path = Path(tmp.name)
            async with sem:
                res = await asyncio.to_thread(
                    _predict_single_or_chunked,
                    predictor,
                    tmp_path,
                    ref,
                    enable_chunking,
                )
            res["file_name"] = Path(up.filename or f"utt_{idx + 1}.wav").name
            results.append(res)
        except AudioLoadError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        finally:
            if tmp_path is not None and tmp_path.exists():
                tmp_path.unlink(missing_ok=True)

    return {
        "utterances": results,
        "session": aggregate_session_results(results),
    }
