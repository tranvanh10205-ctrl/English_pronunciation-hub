"""Unit tests for Phase 7 CNN-BiGRU baseline and random_init freezing."""

from __future__ import annotations

from pathlib import Path

import torch
from torch.utils.data import DataLoader

from pronunciation.data.dataset import SpeechFeatureDataset
from pronunciation.models import build_cnn_bigru_from_configs
from pronunciation.training import train_regression
from pronunciation.utils.config import load_project_configs


PROJECT_ROOT = Path(__file__).resolve().parent.parent


def test_cnn_bigru_forward_and_random_init_freeze(tmp_path: Path) -> None:
    assert torch.cuda.is_available()
    device = torch.device("cuda")
    cfg = load_project_configs(PROJECT_ROOT / "configs")

    model = build_cnn_bigru_from_configs(cfg).to(device)
    x = torch.randn(4, 80, 800, device=device)
    mask = torch.zeros(4, 800, dtype=torch.bool, device=device)
    mask[:, :300] = True

    preds, pooled, seq = model(x, valid_mask=mask)
    assert preds.shape == (4, 4)
    assert pooled.shape == (4, 128)
    assert seq.shape == (4, 128, 52)

    cache_path = tmp_path / "dummy.pt"
    torch.save(
        {
            "features": torch.randn(6, 80, 800),
            "valid_lengths": torch.full((6,), 250, dtype=torch.int32),
            "targets": torch.rand(6, 4) * 10.0,
            "totals": torch.rand(6) * 10.0,
            "utt_ids": [f"u{i}" for i in range(6)],
            "speaker_ids": [f"s{i}" for i in range(6)],
        },
        cache_path,
    )
    loader = DataLoader(SpeechFeatureDataset(cache_path), batch_size=3)
    w_before = model.encoder.conv_block1[0].weight.detach().clone()
    summary = train_regression(
        model=model,
        mode="random_init",
        train_loader=loader,
        val_loader=loader,
        device=device,
        run_dir=tmp_path / "ri",
        epochs=1,
    )
    assert torch.allclose(w_before, model.encoder.conv_block1[0].weight.detach())
    assert summary["trainable_param_count"] < summary["total_param_count"]
