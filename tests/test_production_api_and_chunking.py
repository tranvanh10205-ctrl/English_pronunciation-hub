"""Tests for Phase 1 & Phase 3 production upgrades: VAD chunking, Auth, Rate Limit, Size Guard, SQL & Model Gate."""

from __future__ import annotations

import asyncio
import io
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pytest
import soundfile as sf
import torch
from fastapi.testclient import TestClient

import deployment.api.app as api_module
from pronunciation.inference import interpret_scores, split_waveform_vad
from scripts.verify_model_gate import evaluate_quality_gate


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def _make_speech_with_pauses(
    segment_durations_sec: list[float],
    pause_sec: float = 0.35,
    sr: int = 16000,
) -> torch.Tensor:
    """Create a synthetic 16 kHz waveform alternating voiced sine bursts and silent pauses."""
    parts: list[np.ndarray] = []
    for idx, dur in enumerate(segment_durations_sec):
        n = int(sr * dur)
        t = np.arange(n, dtype=np.float32) / float(sr)
        # Modulated multi-harmonic signal resembling speech energy
        sig = 0.25 * np.sin(2.0 * np.pi * (180.0 + 30.0 * idx) * t) + 0.12 * np.sin(2.0 * np.pi * 440.0 * t)
        parts.append(sig.astype(np.float32))
        if idx < len(segment_durations_sec) - 1:
            parts.append(np.zeros(int(sr * pause_sec), dtype=np.float32))
    return torch.from_numpy(np.concatenate(parts))


def _wav_bytes_from_tensor(wf: torch.Tensor, sr: int = 16000) -> bytes:
    buf = io.BytesIO()
    sf.write(buf, wf.detach().cpu().numpy(), sr, format="WAV", subtype="PCM_16")
    return buf.getvalue()


class _DummyPredictor:
    """Fast deterministic predictor for CI/unit testing of API guards, concurrency, and chunking."""

    def __init__(self, delay_sec: float = 0.0) -> None:
        self.run_name = "dummy_test_run"
        self.arch = "w2v2_fusion"
        self.device = "cpu"
        self.delay_sec = delay_sec
        self.active = 0
        self.max_observed_active = 0

    def predict(
        self,
        audio_path: str | Path,
        reference_text: str | None = None,
        reference_source: str = "user",
    ) -> dict:
        self.active += 1
        self.max_observed_active = max(self.max_observed_active, self.active)
        try:
            if self.delay_sec > 0:
                time.sleep(self.delay_sec)
            scores = {"accuracy": 8.1, "fluency": 8.4, "completeness": 9.5, "prosodic": 8.2}
            has_ref = bool(reference_text and reference_text.strip())
            return {
                "model_run": self.run_name,
                "architecture": self.arch,
                "device": self.device,
                "has_reference_text": has_ref,
                "reference_text_source": reference_source if has_ref else "none",
                "reference_text": reference_text.strip() if has_ref else None,
                "asr_transcript": "hello world practice speaking",
                "speaking_rate_wpm": 120.0,
                "was_truncated": False,
                "scores": scores,
                "raw_neural_completeness": 9.5,
                "assessment": interpret_scores(scores, has_reference_text=has_ref),
                "quality_gate": {"ok": True, "warnings": []},
                "alignment": None,
            }
        finally:
            self.active -= 1


@pytest.fixture(autouse=True)
def _reset_api_state(monkeypatch: pytest.MonkeyPatch) -> None:
    api_module._RATE_LIMITER.reset()
    api_module._LOOP_SEMAPHORES.clear()
    monkeypatch.delenv("REQUIRE_AUTH", raising=False)
    monkeypatch.delenv("AI_API_SECRET", raising=False)
    monkeypatch.setenv("MAX_UPLOAD_MB", "10")
    monkeypatch.setenv("RATE_LIMIT_PER_MIN", "20")
    monkeypatch.setenv("MAX_CONCURRENT_INFERENCE", "2")
    monkeypatch.setenv("ENABLE_VAD_CHUNKING", "1")
    monkeypatch.setenv("VAD_MAX_CHUNK_SEC", "10.0")


def test_vad_chunking_splits_long_audio_at_pauses() -> None:
    # 5 segments of 5.5s with 0.35s pauses -> ~28.9s total
    wf = _make_speech_with_pauses([5.5, 5.5, 5.5, 5.5, 5.5], pause_sec=0.35)
    chunks = split_waveform_vad(wf, sample_rate=16000, max_chunk_sec=10.0, min_chunk_sec=1.5, pause_ms=200)

    assert len(chunks) >= 3
    total_samples = 0
    for idx, ch in enumerate(chunks):
        assert ch.duration_sec <= 10.01
        assert ch.waveform.numel() > 0
        total_samples += ch.waveform.numel()
        if idx > 0:
            assert abs(ch.start_sec - chunks[idx - 1].end_sec) <= 0.005
    assert total_samples == wf.numel()

    # Short audio (<= 10s) stays a single chunk
    short_wf = _make_speech_with_pauses([3.0])
    short_chunks = split_waveform_vad(short_wf, sample_rate=16000, max_chunk_sec=10.0)
    assert len(short_chunks) == 1
    assert short_chunks[0].waveform.numel() == short_wf.numel()


def test_api_health_exposes_production_limits() -> None:
    client = TestClient(api_module.app)
    resp = client.get("/api/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["version"] == "2.0.0"
    limits = body["production_limits"]
    assert limits["max_upload_mb"] == 10.0
    assert limits["max_concurrent_inference"] == 2
    assert limits["vad_chunking_enabled"] is True


def test_api_auth_guard_enforces_api_key(monkeypatch: pytest.MonkeyPatch) -> None:
    dummy = _DummyPredictor()
    monkeypatch.setattr(api_module, "get_predictor", lambda run_name=api_module.DEFAULT_RUN: dummy)
    monkeypatch.setenv("REQUIRE_AUTH", "1")
    monkeypatch.setenv("AI_API_SECRET", "super-secret-test-key")

    wav_bytes = _wav_bytes_from_tensor(_make_speech_with_pauses([1.5]))
    client = TestClient(api_module.app)

    # Missing key -> 401
    r_missing = client.post("/api/predict", files={"file": ("a.wav", wav_bytes, "audio/wav")})
    assert r_missing.status_code == 401

    # Wrong key -> 401
    r_wrong = client.post(
        "/api/predict",
        files={"file": ("a.wav", wav_bytes, "audio/wav")},
        headers={"X-API-Key": "wrong-key"},
    )
    assert r_wrong.status_code == 401

    # Valid X-API-Key -> 200
    r_ok = client.post(
        "/api/predict",
        files={"file": ("a.wav", wav_bytes, "audio/wav")},
        headers={"X-API-Key": "super-secret-test-key"},
    )
    assert r_ok.status_code == 200
    assert r_ok.json()["scores"]["accuracy"] == 8.1


def test_api_upload_size_limit_returns_413(monkeypatch: pytest.MonkeyPatch) -> None:
    dummy = _DummyPredictor()
    monkeypatch.setattr(api_module, "get_predictor", lambda run_name=api_module.DEFAULT_RUN: dummy)
    monkeypatch.setenv("MAX_UPLOAD_MB", "0.1")  # ~102 KB

    oversized_bytes = b"0" * (200 * 1024)
    client = TestClient(api_module.app)
    resp = client.post("/api/predict", files={"file": ("big.wav", oversized_bytes, "audio/wav")})
    assert resp.status_code == 413


def test_api_rate_limiter_returns_429(monkeypatch: pytest.MonkeyPatch) -> None:
    dummy = _DummyPredictor()
    monkeypatch.setattr(api_module, "get_predictor", lambda run_name=api_module.DEFAULT_RUN: dummy)
    monkeypatch.setenv("RATE_LIMIT_PER_MIN", "3")

    wav_bytes = _wav_bytes_from_tensor(_make_speech_with_pauses([1.0]))
    client = TestClient(api_module.app)

    for _ in range(3):
        r = client.post("/api/predict", files={"file": ("ok.wav", wav_bytes, "audio/wav")})
        assert r.status_code == 200

    r_blocked = client.post("/api/predict", files={"file": ("blocked.wav", wav_bytes, "audio/wav")})
    assert r_blocked.status_code == 429
    assert "Retry-After" in r_blocked.headers


def test_api_predict_long_audio_uses_vad_chunking(monkeypatch: pytest.MonkeyPatch) -> None:
    dummy = _DummyPredictor()
    monkeypatch.setattr(api_module, "get_predictor", lambda run_name=api_module.DEFAULT_RUN: dummy)

    # ~24s audio -> should split into >= 3 chunks <= 10s
    long_wf = _make_speech_with_pauses([6.0, 6.0, 6.0, 5.0], pause_sec=0.35)
    wav_bytes = _wav_bytes_from_tensor(long_wf)

    client = TestClient(api_module.app)
    resp = client.post(
        "/api/predict",
        files={"file": ("part2.wav", wav_bytes, "audio/wav")},
        data={"reference_text": "hello world practice speaking"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["chunked"] is True
    assert body["chunk_count"] >= 3
    assert body["was_truncated"] is False
    assert len(body["chunks"]) == body["chunk_count"]
    assert all(0.0 <= body["scores"][k] <= 10.0 for k in ("accuracy", "fluency", "completeness", "prosodic"))


def test_api_semaphore_caps_concurrent_inference(monkeypatch: pytest.MonkeyPatch) -> None:
    dummy = _DummyPredictor(delay_sec=0.08)
    monkeypatch.setattr(api_module, "get_predictor", lambda run_name=api_module.DEFAULT_RUN: dummy)
    monkeypatch.setenv("MAX_CONCURRENT_INFERENCE", "2")
    monkeypatch.setenv("RATE_LIMIT_PER_MIN", "50")

    wav_bytes = _wav_bytes_from_tensor(_make_speech_with_pauses([1.0]))

    async def _run_five_concurrent() -> list[int]:
        import httpx

        transport = httpx.ASGITransport(app=api_module.app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as ac:
            tasks = [
                ac.post("/api/predict", files={"file": (f"u{i}.wav", wav_bytes, "audio/wav")})
                for i in range(5)
            ]
            responses = await asyncio.gather(*tasks)
            return [r.status_code for r in responses]

    statuses = asyncio.run(_run_five_concurrent())
    assert statuses == [200, 200, 200, 200, 200]
    assert dummy.max_observed_active <= 2


def test_supabase_sql_migrations_and_model_quality_gate() -> None:
    m1 = (PROJECT_ROOT / "supabase" / "migrations" / "0001_initial_schema.sql").read_text(encoding="utf-8")
    m2 = (PROJECT_ROOT / "supabase" / "migrations" / "0002_seed_prompts.sql").read_text(encoding="utf-8")

    for table in ("public.users", "public.prompts", "public.practice_sessions", "public.attempts", "public.weak_words"):
        assert f"CREATE TABLE IF NOT EXISTS {table}" in m1
        assert f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY" in m1

    assert "'recordings'" in m1 and "storage.buckets" in m1
    assert m2.count("INSERT INTO public.prompts") >= 70

    passed, checks = evaluate_quality_gate(
        PROJECT_ROOT / "experiments" / "results" / "stage2_comparison.json",
        run_name="stage2_w2v2_tstcc_finetune",
    )
    assert passed is True
    assert len(checks) == 6


@pytest.mark.skipif(
    not (PROJECT_ROOT / "experiments" / "checkpoints" / "stage1_supervised_bigru_cccmse" / "ckp_best.pt").exists(),
    reason="Real model checkpoint not present in CI runner",
)
def test_real_checkpoint_vad_chunking_integration() -> None:
    """Verify real neural checkpoint handles a 15-second synthetic recording via VAD chunking."""
    long_wf = _make_speech_with_pauses([5.0, 5.0, 4.5], pause_sec=0.35)
    wav_bytes = _wav_bytes_from_tensor(long_wf)

    client = TestClient(api_module.app)
    resp = client.post(
        "/api/predict",
        files={"file": ("long_real.wav", wav_bytes, "audio/wav")},
        data={"model_run": "stage1_supervised_bigru_cccmse"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["chunked"] is True
    assert body["chunk_count"] >= 2
    assert all(0.0 <= body["scores"][k] <= 10.0 for k in ("accuracy", "fluency", "completeness", "prosodic"))
