"""Log-Mel spectrogram extraction, length framing, and train-only standardization."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Iterable

import torch
import torchaudio


class LogMelExtractor:
    """Deterministic log-Mel spectrogram extractor shared by training and inference."""

    def __init__(self, cfg: dict[str, Any]) -> None:
        self.sample_rate = int(cfg["sample_rate"])
        self.n_mels = int(cfg["n_mels"])
        self.n_fft = int(cfg["n_fft"])
        self.win_length = int(cfg["win_length"])
        self.hop_length = int(cfg["hop_length"])
        self.f_min = float(cfg.get("f_min", 0.0))
        self.f_max = float(cfg.get("f_max", self.sample_rate / 2.0))
        self.power = float(cfg.get("power", 2.0))
        self.log_eps = float(cfg.get("log_eps", 1e-6))

        self.mel_transform = torchaudio.transforms.MelSpectrogram(
            sample_rate=self.sample_rate,
            n_fft=self.n_fft,
            win_length=self.win_length,
            hop_length=self.hop_length,
            f_min=self.f_min,
            f_max=self.f_max,
            n_mels=self.n_mels,
            power=self.power,
            center=True,
        )

    @torch.no_grad()
    def extract(self, waveform: torch.Tensor) -> torch.Tensor:
        """Convert 1D waveform ``(num_samples,)`` to ``(n_mels, T_frames)`` float32 tensor."""
        if waveform.ndim != 1:
            raise ValueError(f"Expected 1D waveform, got shape {tuple(waveform.shape)}")
        mel = self.mel_transform(waveform.float().unsqueeze(0)).squeeze(0)
        log_mel = torch.log(mel.clamp(min=self.log_eps))
        if not torch.isfinite(log_mel).all():
            raise RuntimeError("Non-finite values encountered in log-Mel spectrogram")
        return log_mel


class EnrichedAcousticExtractor(LogMelExtractor):
    """Extracts 163-channel acoustic+prosodic features: 80 log-Mel + 80 Delta + 3 prosody proxies."""

    def __init__(self, cfg: dict[str, Any]) -> None:
        super().__init__(cfg)
        self.register_bins = torch.linspace(0.0, 1.0, steps=self.n_mels, dtype=torch.float32).unsqueeze(1)

    @torch.no_grad()
    def extract(self, waveform: torch.Tensor) -> torch.Tensor:
        """Return ``(2 * n_mels + 3, T_frames)`` float32 tensor."""
        if waveform.ndim != 1:
            raise ValueError(f"Expected 1D waveform, got shape {tuple(waveform.shape)}")
        mel_power = self.mel_transform(waveform.float().unsqueeze(0)).squeeze(0)  # (80, T)
        log_mel = torch.log(mel_power.clamp(min=self.log_eps))
        delta = torchaudio.functional.compute_deltas(log_mel)

        # 3 prosody/rhythm frame descriptors: log energy, Mel spectral centroid, spectral flux
        log_energy = torch.log(mel_power.mean(dim=0, keepdim=True).clamp(min=self.log_eps))
        mel_probs = mel_power / mel_power.sum(dim=0, keepdim=True).clamp(min=1e-8)
        centroid = (mel_probs * self.register_bins).sum(dim=0, keepdim=True)
        flux = torch.sqrt(delta.square().mean(dim=0, keepdim=True).clamp(min=1e-8))

        out = torch.cat([log_mel, delta, log_energy, centroid, flux], dim=0)
        if not torch.isfinite(out).all():
            raise RuntimeError("Non-finite values encountered in enriched acoustic features")
        return out


def pad_or_truncate(
    spec: torch.Tensor,
    max_frames: int,
    pad_value: float = 0.0,
) -> tuple[torch.Tensor, int, int, bool]:
    """Pad or truncate ``(C, T)`` spectrogram to ``(C, max_frames)``.

    Returns:
        framed: ``(C, max_frames)`` tensor.
        valid_length: Effective number of real frames in ``[1, max_frames]``.
        orig_frames: Original frame count before truncation/padding.
        was_truncated: Whether ``orig_frames > max_frames``.
    """
    if spec.ndim != 2:
        raise ValueError(f"Expected 2D spectrogram (C, T), got {tuple(spec.shape)}")
    n_channels, orig_frames = spec.shape
    if orig_frames >= max_frames:
        return spec[:, :max_frames].clone(), max_frames, orig_frames, orig_frames > max_frames

    out = torch.full((n_channels, max_frames), fill_value=pad_value, dtype=spec.dtype)
    out[:, :orig_frames] = spec
    return out, orig_frames, orig_frames, False


class ChannelStandardizer:
    """Per-frequency-bin z-score normalizer fitted strictly on valid train frames."""

    def __init__(self, mean: torch.Tensor | None = None, std: torch.Tensor | None = None, eps: float = 1e-6) -> None:
        self.mean = mean
        self.std = std
        self.eps = eps

    def fit(self, specs: Iterable[torch.Tensor], valid_lengths: Iterable[int]) -> "ChannelStandardizer":
        """Compute per-channel mean and std over valid frames ``[:, :vlen]`` only."""
        channel_sum: torch.Tensor | None = None
        channel_sq_sum: torch.Tensor | None = None
        total_frames = 0

        for spec, vlen in zip(specs, valid_lengths):
            if vlen <= 0:
                continue
            valid_slice = spec[:, :vlen].to(dtype=torch.float64)
            if channel_sum is None:
                n_ch = valid_slice.shape[0]
                channel_sum = torch.zeros(n_ch, dtype=torch.float64)
                channel_sq_sum = torch.zeros(n_ch, dtype=torch.float64)
            channel_sum += valid_slice.sum(dim=1)
            channel_sq_sum += valid_slice.square().sum(dim=1)
            total_frames += int(vlen)

        if channel_sum is None or channel_sq_sum is None or total_frames == 0:
            raise ValueError("Cannot fit ChannelStandardizer on zero valid frames")

        mean = channel_sum / total_frames
        var = (channel_sq_sum / total_frames) - mean.square()
        std = torch.sqrt(var.clamp(min=0.0)).clamp(min=self.eps)

        self.mean = mean.to(dtype=torch.float32)
        self.std = std.to(dtype=torch.float32)
        return self

    def transform(self, padded_spec: torch.Tensor, valid_length: int) -> torch.Tensor:
        """Standardize ``(C, T)`` or ``(N, C, T)`` and zero-mask padded positions."""
        if self.mean is None or self.std is None:
            raise RuntimeError("ChannelStandardizer must be fitted or loaded before transform()")

        if padded_spec.ndim == 2:
            norm = (padded_spec - self.mean.unsqueeze(1)) / self.std.unsqueeze(1)
            if valid_length < norm.shape[1]:
                norm[:, valid_length:] = 0.0
            return norm
        raise ValueError(f"Expected 2D spectrogram (C, T), got {tuple(padded_spec.shape)}")

    def transform_batch(self, batch_specs: torch.Tensor, valid_lengths: torch.Tensor) -> torch.Tensor:
        """Standardize ``(N, C, T)`` tensor and enforce zero padding beyond ``valid_lengths``."""
        if self.mean is None or self.std is None:
            raise RuntimeError("ChannelStandardizer must be fitted or loaded before transform_batch()")
        norm = (batch_specs - self.mean.view(1, -1, 1)) / self.std.view(1, -1, 1)
        max_frames = batch_specs.shape[2]
        frame_idx = torch.arange(max_frames, device=batch_specs.device).unsqueeze(0)
        mask = (frame_idx < valid_lengths.unsqueeze(1)).unsqueeze(1)
        return torch.where(mask, norm, torch.zeros_like(norm))

    def save(self, path: str | Path) -> None:
        if self.mean is None or self.std is None:
            raise RuntimeError("Cannot save unfitted ChannelStandardizer")
        payload = {
            "eps": self.eps,
            "n_channels": int(self.mean.numel()),
            "mean": [round(float(x), 8) for x in self.mean.tolist()],
            "std": [round(float(x), 8) for x in self.std.tolist()],
        }
        out_path = Path(path)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    @classmethod
    def load(cls, path: str | Path) -> "ChannelStandardizer":
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
        mean = torch.tensor(payload["mean"], dtype=torch.float32)
        std = torch.tensor(payload["std"], dtype=torch.float32)
        return cls(mean=mean, std=std, eps=float(payload.get("eps", 1e-6)))
