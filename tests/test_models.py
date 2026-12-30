"""Unit and GPU smoke tests for Phase 4 TS-TCC speech adaptation."""

from __future__ import annotations

from pathlib import Path

import pytest
import torch

from pronunciation.data.augmentations import SpeechContrastiveAugmenter
from pronunciation.models import (
    MultiTargetRegressionLoss,
    NTXentLoss,
    PronunciationTSTCC,
    build_model_from_configs,
)
from pronunciation.utils.config import load_project_configs


PROJECT_ROOT = Path(__file__).resolve().parent.parent


def test_augmenter_preserves_multichannel_and_padding() -> None:
    cfg = load_project_configs(PROJECT_ROOT / "configs")
    aug = SpeechContrastiveAugmenter(cfg["training"]["pretrain"]["augmentations"], seed=7)

    # Distinct per-channel values so any pat[0, warp] bug would collapse channels
    spec = torch.arange(80, dtype=torch.float32).unsqueeze(1).repeat(1, 200)
    spec[:, 120:] = 0.0
    weak, strong = aug.augment_sample(spec, valid_length=120)

    assert weak.shape == (80, 200)
    assert strong.shape == (80, 200)
    assert torch.all(weak[:, 120:] == 0.0)
    assert torch.all(strong[:, 120:] == 0.0)
    # Channel 79 must remain significantly larger than channel 0 on unmasked frames
    assert strong[79, :120].mean() > strong[0, :120].mean() + 20.0


def test_ntxent_handles_dynamic_batch_sizes() -> None:
    loss_fn = NTXentLoss(temperature=0.2, use_cosine_similarity=True)
    for bsz in (1, 2, 5, 16):
        z1 = torch.randn(bsz, 32)
        z2 = torch.randn(bsz, 32)
        val = loss_fn(z1, z2)
        assert torch.isfinite(val)
        if bsz == 1:
            assert float(val.item()) == 0.0
        else:
            assert float(val.item()) > 0.0


def test_encoder_downsampling_and_min_utterance_length_compatibility() -> None:
    cfg = load_project_configs(PROJECT_ROOT / "configs")
    model = build_model_from_configs(cfg)

    # Shortest SpeechOcean762 utterance is ~160 frames; longest padded is 800 frames
    x = torch.randn(4, 80, 800)
    valid_mask = torch.zeros(4, 800, dtype=torch.bool)
    valid_mask[:, :160] = True

    feat_seq, out_mask, out_lengths = model.encoder(x, valid_mask=valid_mask)
    assert feat_seq.shape == (4, 128, 52)
    assert out_mask is not None and out_mask.shape == (4, 52)
    assert out_lengths is not None
    # 160 frames -> 12 output steps > TC timesteps (8)
    assert int(out_lengths.min().item()) == 12
    assert int(out_lengths.min().item()) > model.temporal_contrasting.timestep

    ssl = model.forward_pretrain(x, x.clone(), valid_mask=valid_mask)
    assert torch.isfinite(ssl["loss"])
    assert ssl["zis"].shape == (4, 32)


def test_cuda_forward_backward_amp_and_checkpoint_roundtrip(tmp_path: Path) -> None:
    assert torch.cuda.is_available(), "CUDA required for GPU model test"
    device = torch.device("cuda")
    cfg = load_project_configs(PROJECT_ROOT / "configs")
    model = build_model_from_configs(cfg).to(device)

    x = torch.randn(6, 80, 800, device=device)
    valid_mask = torch.zeros(6, 800, dtype=torch.bool, device=device)
    valid_mask[0, :180] = True
    valid_mask[1:, :600] = True
    targets = torch.rand(6, 4, device=device) * 10.0

    # SSL backward
    model.train()
    ssl = model.forward_pretrain(x, x * 0.98 + 0.01, valid_mask=valid_mask)
    ssl["loss"].backward()
    assert model.encoder.conv_block1[0].weight.grad is not None
    assert torch.isfinite(model.encoder.conv_block1[0].weight.grad).all()
    model.zero_grad()

    # Supervised AMP forward/backward
    criterion = MultiTargetRegressionLoss("smooth_l1", smooth_l1_beta=0.5)
    with torch.amp.autocast("cuda"):
        preds, pooled, _ = model(x, valid_mask=valid_mask)
        loss, breakdown = criterion(preds, targets)
    assert preds.shape == (6, 4)
    assert pooled.shape == (6, 128)
    assert set(breakdown.keys()) == {"accuracy", "fluency", "completeness", "prosodic"}
    loss.backward()
    assert model.regression_head[0].weight.grad is not None

    # Freeze encoder check for linear probe
    model.set_encoder_trainable(False)
    assert all(not p.requires_grad for p in model.encoder.parameters())
    assert all(p.requires_grad for p in model.regression_head.parameters())

    # Checkpoint roundtrip
    model.eval()
    with torch.no_grad():
        p1, _, _ = model(x, valid_mask=valid_mask)
    ckpt = tmp_path / "m.pt"
    torch.save(model.state_dict(), ckpt)
    m2: PronunciationTSTCC = build_model_from_configs(cfg).to(device)
    m2.load_state_dict(torch.load(ckpt, map_location=device, weights_only=True))
    m2.eval()
    with torch.no_grad():
        p2, _, _ = m2(x, valid_mask=valid_mask)
    assert torch.allclose(p1, p2, atol=1e-6)
