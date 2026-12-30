"""Unit tests for Stage 2 Wav2Vec2 forced alignment and multimodal fusion model."""

from __future__ import annotations

from pathlib import Path

import torch

from pronunciation.asr import Wav2Vec2Aligner, edit_distance
from pronunciation.asr.aligner import lcs_length
from pronunciation.models import build_w2v2_fusion_from_configs
from pronunciation.utils.config import load_project_configs


PROJECT_ROOT = Path(__file__).resolve().parent.parent


def test_edit_distance_and_lcs() -> None:
    assert edit_distance(["WE", "CALL", "IT", "BEAR"], ["WE", "CALL", "BEAR"]) == 1
    assert lcs_length(["WE", "CALL", "IT", "BEAR"], ["UM", "WE", "CALL", "BEAR"]) == 3


def test_w2v2_fusion_model_ssl_and_regression_cuda() -> None:
    assert torch.cuda.is_available()
    device = torch.device("cuda")
    cfg = load_project_configs(
        PROJECT_ROOT / "configs",
        override_path=PROJECT_ROOT / "configs" / "stage2_w2v2.yaml",
    )
    model = build_w2v2_fusion_from_configs(cfg).to(device)
    x = torch.randn(4, 768, 500, device=device)
    mask = torch.zeros(4, 500, dtype=torch.bool, device=device)
    mask[:, :180] = True
    align = torch.randn(4, 12, device=device)

    ssl = model.forward_pretrain(x, x * 0.99, valid_mask=mask)
    assert torch.isfinite(ssl["loss"])
    ssl["loss"].backward()
    model.zero_grad()

    preds, joint, seq = model(x, valid_mask=mask, align_features=align)
    assert preds.shape == (4, 4)
    assert joint.shape == (4, 160)
    assert seq.shape == (4, 128, 65)


def test_wav2vec2_aligner_offline_load_and_alignment() -> None:
    assert torch.cuda.is_available()
    aligner = Wav2Vec2Aligner(PROJECT_ROOT / "data" / "cache" / "torch_hub", torch.device("cuda"))
    wf = torch.randn(16000) * 0.05
    hid, lp = aligner.extract_embeddings_and_emissions(wf)
    assert hid.ndim == 2 and hid.shape[1] == 768
    assert lp.ndim == 2 and lp.shape[1] == 29
    res = aligner.align_and_score(lp, "WE CALL IT BEAR", duration_sec=1.0)
    assert len(res.word_alignments) == 4
    assert len(res.alignment_vector) == 12
