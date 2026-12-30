"""Unit and GPU smoke tests for Stage 1 upgrades."""

from __future__ import annotations

from pathlib import Path

import torch

from pronunciation.data.augmentations import SpeechContrastiveAugmenter
from pronunciation.models import MultiTargetRegressionLoss, build_model_from_configs
from pronunciation.preprocessing import EnrichedAcousticExtractor, pad_or_truncate
from pronunciation.utils.config import load_project_configs


PROJECT_ROOT = Path(__file__).resolve().parent.parent


def test_enriched_extractor_163_channels() -> None:
    cfg = load_project_configs(PROJECT_ROOT / "configs", override_path=PROJECT_ROOT / "configs" / "stage1_v2.yaml")
    ext = EnrichedAcousticExtractor(cfg["preprocessing"])
    wf = torch.randn(16000 * 2) * 0.1
    feat = ext.extract(wf)
    assert feat.shape[0] == 163
    assert torch.isfinite(feat).all()
    framed, vlen, _, trunc = pad_or_truncate(feat, max_frames=1000)
    assert framed.shape == (163, 1000)
    assert vlen == feat.shape[1] and trunc is False


def test_ccc_mse_loss_handles_constant_completeness() -> None:
    loss_fn = MultiTargetRegressionLoss(loss_fn="ccc_mse", ccc_weight=0.5)
    targets = torch.tensor(
        [
            [8.0, 8.0, 10.0, 8.0],
            [6.0, 7.0, 10.0, 6.0],
            [9.0, 9.0, 10.0, 9.0],
            [5.0, 6.0, 10.0, 5.0],
        ]
    )
    preds = targets.clone() + 0.2
    preds.requires_grad_(True)
    loss, breakdown = loss_fn(preds, targets)
    assert torch.isfinite(loss)
    loss.backward()
    assert preds.grad is not None and torch.isfinite(preds.grad).all()
    assert "completeness" in breakdown


def test_vectorized_augmenter_and_tstcc_bigru_cuda() -> None:
    assert torch.cuda.is_available()
    device = torch.device("cuda")
    cfg = load_project_configs(PROJECT_ROOT / "configs", override_path=PROJECT_ROOT / "configs" / "stage1_v2.yaml")

    model = build_model_from_configs(cfg).to(device)
    assert model.seq_gru is not None

    x = torch.randn(4, 163, 1000)
    vlens = torch.tensor([200, 500, 800, 1000], dtype=torch.long)
    aug = SpeechContrastiveAugmenter(cfg["training"]["pretrain"]["augmentations"], seed=42)
    aug1, aug2 = aug.augment_batch(x, valid_lengths=vlens)
    assert aug1.shape == (4, 163, 1000)
    assert torch.all(aug1[0, :, 200:] == 0.0)
    assert torch.all(aug2[0, :, 200:] == 0.0)

    mask = torch.arange(1000).unsqueeze(0) < vlens.unsqueeze(1)
    ssl_out = model.forward_pretrain(aug1.to(device), aug2.to(device), valid_mask=mask.to(device))
    assert torch.isfinite(ssl_out["loss"])
    ssl_out["loss"].backward()
    model.zero_grad()

    preds, pooled, seq = model(x.to(device), valid_mask=mask.to(device))
    assert preds.shape == (4, 4)
    assert pooled.shape == (4, 128)
    assert seq.shape == (4, 128, 65)
