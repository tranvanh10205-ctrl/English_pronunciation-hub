"""Unit and GPU smoke tests for Phase 5 training and metrics."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import torch
from torch.utils.data import DataLoader

from pronunciation.data.dataset import SpeechFeatureDataset
from pronunciation.evaluation.metrics import compute_regression_metrics
from pronunciation.models import build_model_from_configs
from pronunciation.training import load_pretrained_encoder, train_regression, train_self_supervised
from pronunciation.utils.config import load_project_configs


PROJECT_ROOT = Path(__file__).resolve().parent.parent


def _make_dummy_loader(tmp_path: Path, name: str, n: int = 8) -> DataLoader:
    path = tmp_path / f"{name}.pt"
    torch.save(
        {
            "features": torch.randn(n, 80, 800),
            "valid_lengths": torch.full((n,), 250, dtype=torch.int32),
            "targets": torch.rand(n, 4) * 10.0,
            "totals": torch.rand(n) * 10.0,
            "utt_ids": [f"{name}_{i}" for i in range(n)],
            "speaker_ids": [f"spk_{i}" for i in range(n)],
        },
        path,
    )
    return DataLoader(SpeechFeatureDataset(path), batch_size=4, shuffle=(name == "train"))


def test_regression_metrics_handles_constant_target() -> None:
    y_true = np.array(
        [
            [8.0, 7.0, 10.0, 8.0],
            [9.0, 8.0, 10.0, 9.0],
            [6.0, 6.0, 10.0, 7.0],
            [7.0, 9.0, 10.0, 6.0],
        ]
    )
    y_pred = np.array(
        [
            [7.9, 7.1, 10.0, 8.1],
            [8.8, 8.2, 10.0, 8.9],
            [6.2, 6.1, 10.0, 7.1],
            [7.1, 8.9, 10.0, 6.2],
        ]
    )
    res = compute_regression_metrics(y_true, y_pred)
    assert res["per_target"]["completeness"]["mae"] == 0.0
    assert res["per_target"]["completeness"]["pearson_r"] is None
    assert res["per_target"]["completeness"]["spearman_rho"] is None
    assert res["per_target"]["accuracy"]["pearson_r"] > 0.99


def test_ssl_and_downstream_modes_end_to_end_cuda(tmp_path: Path) -> None:
    assert torch.cuda.is_available()
    device = torch.device("cuda")
    cfg = load_project_configs(PROJECT_ROOT / "configs")

    tr_loader = _make_dummy_loader(tmp_path, "train", n=8)
    va_loader = _make_dummy_loader(tmp_path, "val", n=4)

    # 1. Self-supervised pretraining smoke run
    ssl_model = build_model_from_configs(cfg).to(device)
    ssl_dir = tmp_path / "ssl"
    ssl_sum = train_self_supervised(
        model=ssl_model,
        train_loader=tr_loader,
        val_loader=va_loader,
        aug_cfg=cfg["training"]["pretrain"]["augmentations"],
        device=device,
        run_dir=ssl_dir,
        epochs=2,
        grad_accum_steps=1,
    )
    assert (ssl_dir / "ckp_best.pt").exists()
    assert ssl_sum["best_epoch"] in (1, 2)

    # 2. Linear probe keeps encoder weights frozen
    lp_model = build_model_from_configs(cfg).to(device)
    load_pretrained_encoder(lp_model, ssl_dir / "ckp_best.pt", device=device)
    enc_w_before = lp_model.encoder.conv_block1[0].weight.detach().clone()
    lp_dir = tmp_path / "lp"
    lp_sum = train_regression(
        model=lp_model,
        mode="linear_probe",
        train_loader=tr_loader,
        val_loader=va_loader,
        device=device,
        run_dir=lp_dir,
        epochs=2,
        early_stopping_patience=5,
    )
    assert torch.allclose(enc_w_before, lp_model.encoder.conv_block1[0].weight.detach())
    assert lp_sum["trainable_param_count"] < lp_sum["total_param_count"]
    assert (lp_dir / "ckp_best.pt").exists()

    # 3. Fine-tune updates encoder weights
    ft_model = build_model_from_configs(cfg).to(device)
    load_pretrained_encoder(ft_model, ssl_dir / "ckp_best.pt", device=device)
    ft_dir = tmp_path / "ft"
    ft_sum = train_regression(
        model=ft_model,
        mode="fine_tune",
        train_loader=tr_loader,
        val_loader=va_loader,
        device=device,
        run_dir=ft_dir,
        epochs=2,
        early_stopping_patience=5,
    )
    assert ft_sum["trainable_param_count"] == ft_sum["total_param_count"]
    assert (ft_dir / "ckp_best.pt").exists()
