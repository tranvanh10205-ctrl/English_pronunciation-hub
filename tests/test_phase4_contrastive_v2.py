"""Unit tests for Phase 4: Rank-N-Contrast (RnC), Hard Negative SSL, VN corpus curation & speaker-disjoint gate."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest
import soundfile as sf
import torch

from pronunciation.data import (
    PronunciationPreservingAugmenter,
    SyntheticIncompleteFeatureDataset,
    assert_speaker_disjoint,
    filter_records_with_quality_gate,
    scan_l2_arctic_vietnamese,
    synthesize_incomplete_waveform,
)
from pronunciation.models import (
    CompletenessHardNegativeLoss,
    MultiTargetRegressionLoss,
    RankNContrastLoss,
    SpeechW2V2FusionModel,
)


def test_rank_n_contrast_orders_latent_space_by_continuous_scores() -> None:
    rnc = RankNContrastLoss(temperature=1.0)
    # Scores linearly spaced from 2.0 to 9.0
    scores = torch.tensor([[2.0, 2.0, 10.0, 2.0], [4.0, 4.0, 10.0, 4.0], [7.0, 7.0, 10.0, 7.0], [9.0, 9.0, 10.0, 9.0]])

    # Well-ordered embeddings along the unit circle matching score order
    angles = torch.tensor([0.0, 0.35, 0.85, 1.20])
    ordered_emb = torch.stack([torch.cos(angles), torch.sin(angles)], dim=-1).requires_grad_(True)
    # Scrambled embeddings violating score order
    scrambled_emb = ordered_emb.detach()[torch.tensor([0, 3, 1, 2])]

    loss_ordered = rnc(ordered_emb, scores)
    loss_scrambled = rnc(scrambled_emb, scores)

    assert torch.isfinite(loss_ordered)
    assert float(loss_ordered.item()) < float(loss_scrambled.item())

    loss_ordered.backward()
    assert ordered_emb.grad is not None and torch.isfinite(ordered_emb.grad).all()


def test_multi_target_loss_with_rnc_and_hard_negative_margin() -> None:
    crit = MultiTargetRegressionLoss(loss_fn="ccc_mse_rnc", ccc_weight=0.5, rnc_weight=0.15)
    preds = torch.randn(8, 4, requires_grad=True)
    targets = torch.rand(8, 4) * 8.0 + 2.0
    emb = torch.randn(8, 160, requires_grad=True)

    loss, breakdown = crit(preds, targets, embeddings=emb)
    assert torch.isfinite(loss)
    assert "rnc" in breakdown and breakdown["rnc"] > 0.0
    loss.backward()
    assert preds.grad is not None and emb.grad is not None

    hn = CompletenessHardNegativeLoss(margin=0.35)
    z_a = torch.tensor([[1.0, 0.0], [0.0, 1.0]])
    z_p = torch.tensor([[0.99, 0.14], [0.14, 0.99]])
    z_n_far = torch.tensor([[-1.0, 0.0], [0.0, -1.0]])
    z_n_close = torch.tensor([[0.98, 0.20], [0.20, 0.98]])
    assert float(hn(z_a, z_p, z_n_far).item()) == pytest.approx(0.0, abs=1e-5)
    assert float(hn(z_a, z_p, z_n_close).item()) > 0.25


def test_pronunciation_preserving_augmenter_and_w2v2_hard_negative_pretrain() -> None:
    aug = PronunciationPreservingAugmenter(
        {
            "weak_noise_std": 0.03,
            "weak_gain_db": 1.0,
            "mic_tilt_std": 0.04,
            "strong_freq_mask_param": 16,
            "strong_time_mask_param": 12,
            "max_time_mask_frac": 0.15,
            "strong_num_masks": 2,
            "strong_max_segments": 4,
            "strong_noise_std": 0.06,
        },
        seed=7,
    )
    x = torch.randn(4, 64, 100)
    vlens = torch.tensor([60, 80, 50, 90], dtype=torch.long)
    mask = torch.arange(100).unsqueeze(0) < vlens.unsqueeze(1)
    x = x * mask.unsqueeze(1)

    w, s = aug.augment_batch(x, valid_lengths=vlens)
    # Padded tail stays strictly zero
    assert torch.allclose(w[0, :, 60:], torch.zeros_like(w[0, :, 60:]))
    assert torch.allclose(s[2, :, 50:], torch.zeros_like(s[2, :, 50:]))

    hn, hn_mask, keep_ratios = aug.make_completeness_hard_negative(x, vlens, min_drop_frac=0.20, max_drop_frac=0.50)
    assert hn.shape == x.shape
    assert torch.all((keep_ratios >= 0.45) & (keep_ratios <= 0.85))
    assert (hn_mask.sum(dim=1) < vlens).all()

    model = SpeechW2V2FusionModel(input_channels=64, encoder_channels=(32, 32, 32), tc_hidden_dim=32, tc_timesteps=4)
    out = model.forward_pretrain(w, s, valid_mask=mask, hard_neg=hn, hard_neg_mask=hn_mask, lambda_hn=0.35)
    assert torch.isfinite(out["loss"])
    assert torch.isfinite(out["hn_loss"])
    out["loss"].backward()


def test_speaker_disjoint_guard_and_vietnamese_corpus_pipeline(tmp_path: Path) -> None:
    assert_speaker_disjoint({"train": ["s1", "s2"], "val": ["s3"], "vn_test": ["hqtv"]})
    with pytest.raises(ValueError, match="Speaker leakage"):
        assert_speaker_disjoint({"train": ["s1", "hqtv"], "vn_test": ["hqtv", "pnv"]})

    # Build tiny synthetic L2-ARCTIC VN layout (HQTV + PNV)
    sr = 16000
    t = np.arange(int(sr * 2.0), dtype=np.float32) / float(sr)
    good_sig = 0.25 * np.sin(2.0 * np.pi * 240.0 * t)
    silent_sig = np.zeros(int(sr * 2.0), dtype=np.float32)

    for spk, sig in (("HQTV", good_sig), ("PNV", silent_sig)):
        (tmp_path / spk / "wav").mkdir(parents=True)
        (tmp_path / spk / "transcript").mkdir(parents=True)
        sf.write(tmp_path / spk / "wav" / "arctic_a0001.wav", sig, sr, subtype="PCM_16")
        (tmp_path / spk / "transcript" / "arctic_a0001.txt").write_text("author of the danger trail", encoding="utf-8")

    records = scan_l2_arctic_vietnamese(tmp_path)
    assert len(records) == 2

    accepted, rejected = filter_records_with_quality_gate(records, min_active_speech_ratio=0.25)
    assert len(accepted) == 1 and accepted[0].speaker_id == "l2arctic_HQTV"
    assert len(rejected) == 1 and rejected[0]["utt_id"] == "l2arctic_PNV_arctic_a0001"

    # Synthetic incomplete waveform check
    inc_wf, comp_score = synthesize_incomplete_waveform(torch.from_numpy(good_sig), sr, keep_ratio=0.60, mode="middle_drop")
    assert inc_wf.numel() < good_sig.size
    assert 5.5 <= comp_score <= 6.5


def test_synthetic_incomplete_feature_dataset_lowers_completeness_target() -> None:
    class _FakeBase:
        def __len__(self) -> int:
            return 4

        def __getitem__(self, idx: int) -> dict:
            vlen = 80
            feats = torch.ones(16, 100)
            feats[:, vlen:] = 0.0
            return {
                "features": feats,
                "valid_mask": torch.arange(100) < vlen,
                "valid_length": torch.tensor(vlen, dtype=torch.long),
                "targets": torch.tensor([8.0, 8.0, 10.0, 8.0]),
                "total": torch.tensor(8.5),
                "align_features": torch.zeros(12),
                "utt_id": f"utt_{idx}",
                "speaker_id": f"spk_{idx}",
            }

    wrapped = SyntheticIncompleteFeatureDataset(_FakeBase(), incomplete_fraction=0.5, min_drop_frac=0.30, max_drop_frac=0.50, seed=1)
    assert len(wrapped) == 6
    orig = wrapped[0]
    syn = wrapped[4]
    assert float(orig["targets"][2].item()) == 10.0
    assert 4.8 <= float(syn["targets"][2].item()) <= 7.2
    assert int(syn["valid_length"].item()) < int(orig["valid_length"].item())
