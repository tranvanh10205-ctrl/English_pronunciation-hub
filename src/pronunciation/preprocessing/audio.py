"""Audio loading, validation, mono conversion, resampling, and peak normalization."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import soundfile as sf
import torch
import torchaudio


class AudioLoadError(ValueError):
    """Raised when an input audio recording is unreadable, empty, or invalid."""


def load_and_validate_audio(
    audio_path: str | Path,
    target_sr: int = 16000,
    mono: bool = True,
    peak_normalize: bool = True,
    min_duration_sec: float = 0.1,
) -> tuple[torch.Tensor, dict[str, Any]]:
    """Load an audio file, validate integrity, convert to mono, resample, and normalize.

    Returns:
        waveform: 1D float32 tensor of shape ``(num_samples,)``.
        info: Compact metadata dictionary (duration, sample_rate, rms, is_near_silent).
    """
    path = Path(audio_path)
    if not path.exists():
        raise FileNotFoundError(f"Audio file not found: {path.name}")

    try:
        samples, orig_sr = sf.read(str(path), dtype="float32", always_2d=True)
    except Exception as exc:
        raise AudioLoadError(f"Failed to decode audio file {path.name}: {exc}") from exc

    if samples.size == 0 or samples.shape[0] == 0:
        raise AudioLoadError(f"Audio file has zero frames: {path.name}")
    if not np.isfinite(samples).all():
        raise AudioLoadError(f"Audio file contains NaN or Inf values: {path.name}")

    if mono and samples.shape[1] > 1:
        mono_np = samples.mean(axis=1)
    else:
        mono_np = samples[:, 0]

    waveform = torch.from_numpy(np.ascontiguousarray(mono_np, dtype=np.float32))
    if orig_sr != target_sr:
        waveform = torchaudio.functional.resample(waveform.unsqueeze(0), orig_freq=orig_sr, new_freq=target_sr).squeeze(0)

    duration_sec = float(waveform.numel() / target_sr)
    if duration_sec < min_duration_sec:
        raise AudioLoadError(f"Audio duration {duration_sec:.3f}s < minimum {min_duration_sec}s: {path.name}")

    peak = float(waveform.abs().max().item())
    rms = float(torch.sqrt(torch.mean(waveform.square())).item())
    is_near_silent = peak <= 1e-6

    if peak_normalize and peak > 1e-8:
        waveform = waveform / peak

    return waveform, {
        "orig_sr": int(orig_sr),
        "target_sr": int(target_sr),
        "num_samples": int(waveform.numel()),
        "duration_sec": round(duration_sec, 4),
        "raw_peak": round(peak, 6),
        "raw_rms": round(rms, 6),
        "is_near_silent": is_near_silent,
    }
