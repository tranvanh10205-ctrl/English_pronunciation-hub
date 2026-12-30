"""PyTorch Dataset for cached speech spectrogram features and 4-target regression."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import torch
from torch.utils.data import Dataset


class SpeechFeatureDataset(Dataset):
    """Loads precomputed ``(N, C_mel, T_frames)`` features and valid masks."""

    def __init__(self, cache_file: str | Path) -> None:
        super().__init__()
        payload: dict[str, Any] = torch.load(Path(cache_file), map_location="cpu", weights_only=False)
        # Keep float16 storage compact in RAM when saved as float16; cast to float32 per item
        self.features: torch.Tensor = payload["features"]  # (N, C, T)
        self.valid_lengths: torch.Tensor = payload["valid_lengths"].long()  # (N,)
        self.targets: torch.Tensor = payload["targets"].float()  # (N, 4)
        self.totals: torch.Tensor = payload["totals"].float()  # (N,)
        self.align_features: torch.Tensor | None = (
            payload["align_features"].float() if "align_features" in payload else None
        )
        self.utt_ids: list[str] = list(payload["utt_ids"])
        self.speaker_ids: list[str] = list(payload["speaker_ids"])

        if self.features.ndim != 3:
            raise ValueError(f"Expected 3D features (N, C, T), got {tuple(self.features.shape)}")
        if self.targets.ndim != 2 or self.targets.shape[1] != 4:
            raise ValueError(f"Expected 2D targets (N, 4), got {tuple(self.targets.shape)}")

        n_samples, _, max_frames = self.features.shape
        frame_idx = torch.arange(max_frames, dtype=torch.long).unsqueeze(0)
        self.valid_masks: torch.Tensor = frame_idx < self.valid_lengths.unsqueeze(1)  # (N, T)
        if self.valid_masks.shape != (n_samples, max_frames):
            raise RuntimeError("Invalid mask shape mismatch")

    def __len__(self) -> int:
        return self.features.shape[0]

    def __getitem__(self, index: int) -> dict[str, Any]:
        item: dict[str, Any] = {
            "features": self.features[index].float(),
            "valid_mask": self.valid_masks[index],
            "valid_length": self.valid_lengths[index],
            "targets": self.targets[index],
            "total": self.totals[index],
            "utt_id": self.utt_ids[index],
            "speaker_id": self.speaker_ids[index],
        }
        if self.align_features is not None:
            item["align_features"] = self.align_features[index]
        return item
