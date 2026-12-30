"""Audio Quality Gate diagnostics for real-world pronunciation recordings."""

from __future__ import annotations

from typing import Any

import torch


def inspect_audio_quality(
    raw_waveform: torch.Tensor,
    sample_rate: int,
    raw_peak: float,
    raw_rms: float,
) -> dict[str, Any]:
    """Analyze recording quality (silence, clipping, duration, active speech ratio)."""
    duration_sec = float(raw_waveform.numel() / max(1, sample_rate))
    clip_frac = float((raw_waveform.abs() >= 0.999).float().mean().item()) if raw_waveform.numel() > 0 else 0.0

    # Compute 20ms frame RMS for active speech & pause estimation
    frame_len = max(1, int(0.02 * sample_rate))
    n_frames = raw_waveform.numel() // frame_len
    if n_frames > 0:
        frames = raw_waveform[: n_frames * frame_len].view(n_frames, frame_len)
        frame_rms = torch.sqrt(frames.square().mean(dim=1))
        thresh = max(1e-4, raw_rms * 0.25)
        active = frame_rms > thresh
        active_speech_ratio = float(active.float().mean().item())
        # Count internal pauses >= 200ms (10 frames) between first and last active frame
        active_idx = torch.where(active)[0]
        pause_count = 0
        if active_idx.numel() >= 2:
            interior = active[int(active_idx[0].item()) : int(active_idx[-1].item()) + 1]
            silent_run = 0
            for val in interior.tolist():
                if not val:
                    silent_run += 1
                else:
                    if silent_run >= 10:
                        pause_count += 1
                    silent_run = 0
    else:
        active_speech_ratio = 0.0
        pause_count = 0

    warnings: list[str] = []
    if duration_sec < 0.6:
        warnings.append("Recording is very short (< 0.6s); sentence-level scores may be unstable.")
    if duration_sec > 10.0:
        warnings.append("Recording exceeds 10.0s; only the first 10.0s window is analyzed by the neural encoder.")
    if raw_peak < 1e-3 or raw_rms < 5e-4:
        warnings.append("Audio level is extremely low / near-silent; check microphone input gain.")
    if clip_frac > 0.01:
        warnings.append(f"Microphone clipping detected ({clip_frac*100:.1f}% samples saturated).")
    if active_speech_ratio < 0.25:
        warnings.append("Low active speech ratio (< 25%); recording contains mostly silence.")

    return {
        "duration_sec": round(duration_sec, 3),
        "raw_peak": round(float(raw_peak), 5),
        "raw_rms": round(float(raw_rms), 5),
        "clipping_fraction": round(clip_frac, 5),
        "active_speech_ratio": round(active_speech_ratio, 4),
        "long_pause_count": int(pause_count),
        "is_acceptable": len(warnings) == 0,
        "warnings": warnings,
    }
