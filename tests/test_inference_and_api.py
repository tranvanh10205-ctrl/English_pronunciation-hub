"""End-to-end tests for Phase 8 inference engine and FastAPI endpoints."""

from __future__ import annotations

import io
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import soundfile as sf
from fastapi.testclient import TestClient

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from deployment.api.app import app  # noqa: E402
from pronunciation.inference import PronunciationPredictor, aggregate_session_results  # noqa: E402


def test_predictor_guided_vs_free_speech_and_incomplete_detection() -> None:
    df = pd.read_csv(PROJECT_ROOT / "data" / "splits" / "test.csv")
    good_row = df[(df["completeness"] == 10.0) & (df["accuracy"] >= 9.0)].iloc[0]
    inc_row = df[df["completeness"] < 8.0].iloc[0]

    raw_root = PROJECT_ROOT / "data" / "speechocean762"
    predictor = PronunciationPredictor(PROJECT_ROOT, run_name="stage2_w2v2_tstcc_finetune")

    res_good = predictor.predict(raw_root / good_row["wav_relpath"], reference_text=good_row["text"], reference_source="dataset")
    res_inc = predictor.predict(raw_root / inc_row["wav_relpath"], reference_text=inc_row["text"], reference_source="dataset")
    res_free = predictor.predict(raw_root / good_row["wav_relpath"], reference_text=None)

    for k in ("accuracy", "fluency", "completeness", "prosodic"):
        assert 0.0 <= res_good["scores"][k] <= 10.0
        assert 0.0 <= res_inc["scores"][k] <= 10.0

    # Guided reading catches incomplete utterance (< 8.0) vs complete utterance
    assert res_good["scores"]["completeness"] > res_inc["scores"]["completeness"] + 2.0
    assert res_good["assessment"]["criteria"]["completeness"]["reliable"] is True
    assert res_free["has_reference_text"] is False
    assert res_free["assessment"]["criteria"]["completeness"]["reliable"] is False

    sess = aggregate_session_results([res_good, res_inc])
    assert sess["utterance_count"] == 2


def test_predictor_supports_stage1_acoustic_checkpoint(tmp_path: Path) -> None:
    sr = 16000
    t = np.linspace(0.0, 1.2, int(sr * 1.2), endpoint=False, dtype=np.float32)
    wav = 0.3 * np.sin(2 * np.pi * 220 * t)
    wav_path = tmp_path / "tone.wav"
    sf.write(wav_path, wav, sr)

    predictor = PronunciationPredictor(PROJECT_ROOT, run_name="stage1_supervised_bigru_cccmse")
    res = predictor.predict(wav_path)
    assert res["architecture"] == "ts_tcc"
    assert len(res["scores"]) == 4


def test_fastapi_health_predict_and_error_handling() -> None:
    client = TestClient(app)
    root_resp = client.get("/")
    assert root_resp.status_code == 200
    assert "text/html" in root_resp.headers.get("content-type", "")
    assert "Speaking Practice Hub" in root_resp.text
    assert "/api/predict" in root_resp.text
    assert "/api/health" in root_resp.text

    health = client.get("/api/health")
    assert health.status_code == 200
    body = health.json()
    assert body["status"] == "ok"
    assert "stage2_w2v2_tstcc_finetune" in body["available_models"]

    # Valid synthetic WAV upload
    sr = 16000
    t = np.linspace(0.0, 1.0, sr, endpoint=False, dtype=np.float32)
    buf = io.BytesIO()
    sf.write(buf, 0.25 * np.sin(2 * np.pi * 300 * t), sr, format="WAV")
    buf.seek(0)

    resp = client.post(
        "/api/predict",
        files={"file": ("sample.wav", buf.getvalue(), "audio/wav")},
        data={"reference_text": "HELLO WORLD", "model_run": "stage2_w2v2_tstcc_finetune"},
    )
    assert resp.status_code == 200
    pred = resp.json()
    assert set(pred["scores"].keys()) == {"accuracy", "fluency", "completeness", "prosodic"}
    assert pred["has_reference_text"] is True

    # Invalid corrupted bytes -> 400
    bad = client.post(
        "/api/predict",
        files={"file": ("bad.wav", b"not-a-valid-wav-header", "audio/wav")},
    )
    assert bad.status_code == 400
