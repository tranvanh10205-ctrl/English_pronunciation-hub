"""Build speaker-disjoint splits, extract log-Mel features, fit train-only scaler, and cache tensors.

Usage:
    .venv\\Scripts\\python.exe scripts\\prepare_data.py
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import torch

from pronunciation.data.splits import PRIMARY_TARGETS, build_and_save_splits
from pronunciation.preprocessing.audio import load_and_validate_audio
from pronunciation.preprocessing.features import ChannelStandardizer, LogMelExtractor, pad_or_truncate
from pronunciation.utils.config import load_project_configs
from pronunciation.utils.logging import setup_logger


def _extract_split_raw_features(
    split_df: pd.DataFrame,
    raw_root: Path,
    prep_cfg: dict[str, Any],
    extractor: LogMelExtractor,
) -> tuple[torch.Tensor, torch.Tensor, dict[str, Any]]:
    """Extract unnormalized padded log-Mel tensors ``(N, C, T_max)`` and diagnostics."""
    n_samples = len(split_df)
    n_mels = int(prep_cfg["n_mels"])
    max_frames = int(prep_cfg["max_frames"])
    pad_val = float(prep_cfg.get("pad_value", 0.0))
    target_sr = int(prep_cfg["sample_rate"])
    mono = bool(prep_cfg.get("mono", True))
    peak_norm = bool(prep_cfg.get("waveform_peak_normalize", True))

    features = torch.empty((n_samples, n_mels, max_frames), dtype=torch.float32)
    valid_lengths = torch.empty((n_samples,), dtype=torch.int32)

    orig_frames_list: list[int] = []
    truncated_count = 0
    near_silent_count = 0

    for idx, row in enumerate(split_df.itertuples(index=False)):
        wav_path = raw_root / row.wav_relpath
        waveform, audio_info = load_and_validate_audio(
            wav_path,
            target_sr=target_sr,
            mono=mono,
            peak_normalize=peak_norm,
        )
        if audio_info["is_near_silent"]:
            near_silent_count += 1
        spec = extractor.extract(waveform)
        framed, vlen, orig_frames, was_trunc = pad_or_truncate(spec, max_frames=max_frames, pad_value=pad_val)
        features[idx] = framed
        valid_lengths[idx] = vlen
        orig_frames_list.append(orig_frames)
        if was_trunc:
            truncated_count += 1

    orig_arr = np.array(orig_frames_list, dtype=np.int32)
    diag = {
        "utterances": n_samples,
        "truncated_count": truncated_count,
        "truncated_pct": round(100.0 * truncated_count / max(1, n_samples), 2),
        "near_silent_count": near_silent_count,
        "orig_frames_min": int(orig_arr.min()),
        "orig_frames_median": float(np.median(orig_arr)),
        "orig_frames_p95": float(np.percentile(orig_arr, 95)),
        "orig_frames_max": int(orig_arr.max()),
    }
    return features, valid_lengths, diag


def _verify_standardized_stats(features: torch.Tensor, valid_lengths: torch.Tensor) -> dict[str, Any]:
    """Compute post-normalization summary statistics over valid frames only."""
    n_channels = features.shape[1]
    ch_sum = torch.zeros(n_channels, dtype=torch.float64)
    ch_sq = torch.zeros(n_channels, dtype=torch.float64)
    count = 0
    for i in range(features.shape[0]):
        vlen = int(valid_lengths[i].item())
        sl = features[i, :, :vlen].to(torch.float64)
        ch_sum += sl.sum(dim=1)
        ch_sq += sl.square().sum(dim=1)
        count += vlen
    mean = ch_sum / count
    std = torch.sqrt((ch_sq / count - mean.square()).clamp(min=0.0))

    # Also confirm padded regions remain exactly 0.0
    max_frames = features.shape[2]
    frame_idx = torch.arange(max_frames).unsqueeze(0)
    pad_mask = ~(frame_idx < valid_lengths.unsqueeze(1)).unsqueeze(1)
    pad_max_abs = float(features.masked_select(pad_mask).abs().max().item()) if pad_mask.any() else 0.0

    return {
        "finite": bool(torch.isfinite(features).all().item()),
        "mean_abs_max": round(float(mean.abs().max().item()), 6),
        "std_min": round(float(std.min().item()), 6),
        "std_max": round(float(std.max().item()), 6),
        "pad_max_abs": round(pad_max_abs, 8),
    }


def main() -> None:
    project_root = Path(__file__).resolve().parent.parent
    logger = setup_logger("prepare_data", log_file=project_root / "experiments" / "logs" / "prepare_data.log")
    cfg = load_project_configs(project_root / "configs")
    ds_cfg = cfg["dataset"]
    prep_cfg = cfg["preprocessing"]

    raw_root = project_root / ds_cfg["raw_root"]
    splits_dir = project_root / ds_cfg["splits_root"]
    metadata_dir = project_root / ds_cfg["metadata_root"]
    processed_dir = project_root / ds_cfg["processed_root"]
    processed_dir.mkdir(parents=True, exist_ok=True)

    logger.info("Building speaker-disjoint train/val/test splits...")
    split_policy = ds_cfg["split_policy"]
    df, split_summary = build_and_save_splits(
        raw_root=raw_root,
        splits_dir=splits_dir,
        metadata_dir=metadata_dir,
        val_speaker_fraction=float(split_policy["val_speaker_fraction"]),
        seed=int(split_policy["seed"]),
    )

    extractor = LogMelExtractor(prep_cfg)
    raw_by_split: dict[str, tuple[torch.Tensor, torch.Tensor, pd.DataFrame]] = {}
    split_diags: dict[str, Any] = {}

    for split_name in ("train", "val", "test"):
        sub_df = df[df["split"] == split_name].sort_values("utt_id").reset_index(drop=True)
        logger.info(f"Extracting log-Mel features for '{split_name}' ({len(sub_df)} utterances)...")
        feats, vlens, diag = _extract_split_raw_features(sub_df, raw_root, prep_cfg, extractor)
        raw_by_split[split_name] = (feats, vlens, sub_df)
        split_diags[split_name] = diag

    logger.info("Fitting ChannelStandardizer strictly on 'train' valid frames...")
    train_feats, train_vlens, _ = raw_by_split["train"]
    norm_eps = float(prep_cfg["feature_normalization"]["eps"])
    standardizer = ChannelStandardizer(eps=norm_eps).fit(
        train_feats, [int(x) for x in train_vlens.tolist()]
    )
    norm_stats_path = metadata_dir / "feature_norm_stats.json"
    standardizer.save(norm_stats_path)

    # Save preprocessing config snapshot alongside stats
    (metadata_dir / "preprocessing_snapshot.json").write_text(
        json.dumps(prep_cfg, indent=2), encoding="utf-8"
    )

    norm_checks: dict[str, Any] = {}
    for split_name in ("train", "val", "test"):
        feats, vlens, sub_df = raw_by_split[split_name]
        norm_feats = standardizer.transform_batch(feats, vlens)
        norm_checks[split_name] = _verify_standardized_stats(norm_feats, vlens)
        targets = torch.tensor(sub_df[list(PRIMARY_TARGETS)].to_numpy(dtype=np.float32), dtype=torch.float32)
        totals = torch.tensor(sub_df["total"].to_numpy(dtype=np.float32), dtype=torch.float32)

        cache_path = processed_dir / f"{split_name}_features.pt"
        torch.save(
            {
                "features": norm_feats,
                "valid_lengths": vlens,
                "targets": targets,
                "totals": totals,
                "utt_ids": sub_df["utt_id"].tolist(),
                "speaker_ids": sub_df["speaker_id"].tolist(),
                "preprocessing": prep_cfg,
            },
            cache_path,
        )
        logger.info(f"Saved {split_name} cache: {cache_path.name} shape={tuple(norm_feats.shape)}")

    report = {
        "feature_shape_per_sample": [int(prep_cfg["n_mels"]), int(prep_cfg["max_frames"])],
        "split_summary": split_summary["splits"],
        "extraction_diagnostics": split_diags,
        "post_normalization_checks": norm_checks,
    }
    results_dir = project_root / "experiments" / "results"
    results_dir.mkdir(parents=True, exist_ok=True)
    report_path = results_dir / "preprocessing_report.json"
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    logger.info(f"Preprocessing complete. Report written to {report_path}")


if __name__ == "__main__":
    main()
