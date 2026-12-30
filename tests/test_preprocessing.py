"""Unit tests for Phase 3 audio preprocessing, normalization, and speaker-disjoint splits."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import soundfile as sf
import torch

from pronunciation.data.dataset import SpeechFeatureDataset
from pronunciation.data.splits import make_speaker_disjoint_val_split, verify_split_disjointness
from pronunciation.preprocessing.audio import AudioLoadError, load_and_validate_audio
from pronunciation.preprocessing.features import ChannelStandardizer, LogMelExtractor, pad_or_truncate
from pronunciation.utils.config import load_yaml


PROJECT_ROOT = Path(__file__).resolve().parent.parent


def test_audio_loader_valid_mono_and_resampling(tmp_path: Path) -> None:
    sr = 22050
    t = np.linspace(0.0, 0.5, int(sr * 0.5), endpoint=False, dtype=np.float32)
    stereo = np.stack([0.4 * np.sin(2 * np.pi * 440 * t), 0.2 * np.sin(2 * np.pi * 440 * t)], axis=1)
    wav_path = tmp_path / "stereo_22k.wav"
    sf.write(wav_path, stereo, sr)

    wf, info = load_and_validate_audio(wav_path, target_sr=16000, mono=True, peak_normalize=True)
    assert wf.ndim == 1
    assert info["target_sr"] == 16000
    assert abs(info["duration_sec"] - 0.5) < 0.02
    assert torch.isclose(wf.abs().max(), torch.tensor(1.0), atol=1e-4)


def test_audio_loader_rejects_empty_and_handles_silence(tmp_path: Path) -> None:
    empty_wav = tmp_path / "empty.wav"
    sf.write(empty_wav, np.zeros((0, 1), dtype=np.float32), 16000)
    with pytest.raises(AudioLoadError):
        load_and_validate_audio(empty_wav)

    silent_wav = tmp_path / "silent.wav"
    sf.write(silent_wav, np.zeros((8000, 1), dtype=np.float32), 16000)
    wf, info = load_and_validate_audio(silent_wav, target_sr=16000)
    assert info["is_near_silent"] is True
    assert torch.isfinite(wf).all()


def test_log_mel_padding_and_channel_standardizer(tmp_path: Path) -> None:
    prep_cfg = load_yaml(PROJECT_ROOT / "configs" / "preprocessing.yaml")["preprocessing"]
    extractor = LogMelExtractor(prep_cfg)

    wf_short = torch.randn(16000) * 0.1  # 1.0 sec -> ~101 frames
    spec_short = extractor.extract(wf_short)
    assert spec_short.shape[0] == prep_cfg["n_mels"]
    assert torch.isfinite(spec_short).all()

    padded, vlen, orig_f, trunc = pad_or_truncate(spec_short, max_frames=800)
    assert padded.shape == (80, 800)
    assert vlen == orig_f and trunc is False

    wf_long = torch.randn(16000 * 10) * 0.1  # 10 sec -> >800 frames
    spec_long = extractor.extract(wf_long)
    framed_long, vlen_l, orig_l, trunc_l = pad_or_truncate(spec_long, max_frames=800)
    assert framed_long.shape == (80, 800)
    assert vlen_l == 800 and orig_l > 800 and trunc_l is True

    # Fit standardizer on two samples, ensure padded region stays zero
    scaler = ChannelStandardizer(eps=1e-6).fit([padded, framed_long], [vlen, vlen_l])
    norm_short = scaler.transform(padded, vlen)
    assert torch.isfinite(norm_short).all()
    assert torch.all(norm_short[:, vlen:] == 0.0)

    stats_file = tmp_path / "stats.json"
    scaler.save(stats_file)
    reloaded = ChannelStandardizer.load(stats_file)
    assert torch.allclose(scaler.mean, reloaded.mean)
    assert torch.allclose(scaler.std, reloaded.std)


def test_speaker_disjoint_split_prevents_leakage() -> None:
    rows = []
    for i in range(25):
        spk = f"spk_{i:03d}"
        off = "train" if i < 20 else "test"
        for j in range(3):
            rows.append(
                {
                    "utt_id": f"{spk}_{j}",
                    "speaker_id": spk,
                    "official_split": off,
                    "age": 10 if i % 2 == 0 else 25,
                    "gender": "f" if i % 3 == 0 else "m",
                    "accuracy": 8.0,
                    "fluency": 8.0,
                    "completeness": 10.0 if i != 0 else 8.0,
                    "prosodic": 8.0,
                    "total": 8.0,
                }
            )
    df = pd.DataFrame(rows)
    split_df = make_speaker_disjoint_val_split(df, val_speaker_fraction=0.2, seed=42)
    summary = verify_split_disjointness(split_df)
    assert summary["train"]["speakers"] == 16
    assert summary["val"]["speakers"] == 4
    assert summary["test"]["speakers"] == 5


def test_speech_feature_dataset_roundtrip(tmp_path: Path) -> None:
    cache_path = tmp_path / "dummy.pt"
    torch.save(
        {
            "features": torch.randn(3, 80, 800),
            "valid_lengths": torch.tensor([100, 500, 800], dtype=torch.int32),
            "targets": torch.rand(3, 4) * 10.0,
            "totals": torch.rand(3) * 10.0,
            "utt_ids": ["u1", "u2", "u3"],
            "speaker_ids": ["s1", "s2", "s3"],
        },
        cache_path,
    )
    ds = SpeechFeatureDataset(cache_path)
    assert len(ds) == 3
    item = ds[0]
    assert item["features"].shape == (80, 800)
    assert item["valid_mask"].shape == (800,)
    assert int(item["valid_mask"].sum().item()) == 100
    assert item["targets"].shape == (4,)
