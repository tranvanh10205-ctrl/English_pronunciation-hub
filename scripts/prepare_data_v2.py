"""Prepare Stage 1 v2 enriched 163-channel (1000-frame) feature caches using Phase 3 splits.

Reuses ``data/splits/{train,val,test}.csv`` without altering ``data/speechocean762/``
or Phase 3 ``data/processed/`` caches. Fits normalization strictly on ``train`` valid frames.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import torch

from pronunciation.data.splits import PRIMARY_TARGETS
from pronunciation.preprocessing.audio import load_and_validate_audio
from pronunciation.preprocessing.features import ChannelStandardizer, EnrichedAcousticExtractor, pad_or_truncate
from pronunciation.utils.config import load_project_configs
from pronunciation.utils.logging import setup_logger


def _extract_split_raw(
    split_df: pd.DataFrame,
    raw_root: Path,
    prep_cfg: dict[str, Any],
    extractor: EnrichedAcousticExtractor,
) -> tuple[torch.Tensor, torch.Tensor, dict[str, Any]]:
    n_samples = len(split_df)
    n_channels = int(prep_cfg["n_mels"]) * 2 + 3
    max_frames = int(prep_cfg["max_frames"])
    pad_val = float(prep_cfg.get("pad_value", 0.0))
    target_sr = int(prep_cfg["sample_rate"])
    mono = bool(prep_cfg.get("mono", True))
    peak_norm = bool(prep_cfg.get("waveform_peak_normalize", True))

    features = torch.empty((n_samples, n_channels, max_frames), dtype=torch.float32)
    valid_lengths = torch.empty((n_samples,), dtype=torch.int32)
    orig_frames_list: list[int] = []
    truncated = 0

    for idx, row in enumerate(split_df.itertuples(index=False)):
        wf, _ = load_and_validate_audio(
            raw_root / row.wav_relpath,
            target_sr=target_sr,
            mono=mono,
            peak_normalize=peak_norm,
        )
        spec = extractor.extract(wf)
        framed, vlen, orig_f, was_trunc = pad_or_truncate(spec, max_frames=max_frames, pad_value=pad_val)
        features[idx] = framed
        valid_lengths[idx] = vlen
        orig_frames_list.append(orig_f)
        if was_trunc:
            truncated += 1

    orig_arr = np.array(orig_frames_list, dtype=np.int32)
    diag = {
        "utterances": n_samples,
        "truncated_count": truncated,
        "truncated_pct": round(100.0 * truncated / max(1, n_samples), 2),
        "orig_frames_p95": float(np.percentile(orig_arr, 95)),
        "orig_frames_p99": float(np.percentile(orig_arr, 99)),
        "orig_frames_max": int(orig_arr.max()),
    }
    return features, valid_lengths, diag


def main() -> None:
    project_root = Path(__file__).resolve().parent.parent
    cfg = load_project_configs(project_root / "configs", override_path=project_root / "configs" / "stage1_v2.yaml")
    ds_cfg = cfg["dataset"]
    prep_cfg = cfg["preprocessing"]

    logger = setup_logger("prepare_data_v2", log_file=project_root / "experiments" / "logs" / "prepare_data_v2.log")
    raw_root = project_root / ds_cfg["raw_root"]
    splits_dir = project_root / ds_cfg["splits_root"]
    metadata_dir = project_root / ds_cfg["metadata_root"]
    processed_dir = project_root / ds_cfg["processed_root"]
    processed_dir.mkdir(parents=True, exist_ok=True)

    extractor = EnrichedAcousticExtractor(prep_cfg)
    raw_by_split: dict[str, tuple[torch.Tensor, torch.Tensor, pd.DataFrame]] = {}
    diags: dict[str, Any] = {}

    for split_name in ("train", "val", "test"):
        sub_df = pd.read_csv(splits_dir / f"{split_name}.csv")
        logger.info(f"Extracting 163-ch enriched features for '{split_name}' ({len(sub_df)} utts)...")
        feats, vlens, diag = _extract_split_raw(sub_df, raw_root, prep_cfg, extractor)
        raw_by_split[split_name] = (feats, vlens, sub_df)
        diags[split_name] = diag

    logger.info("Fitting ChannelStandardizer strictly on 'train' valid frames...")
    train_feats, train_vlens, _ = raw_by_split["train"]
    standardizer = ChannelStandardizer(eps=float(prep_cfg["feature_normalization"]["eps"])).fit(
        train_feats, [int(x) for x in train_vlens.tolist()]
    )
    standardizer.save(metadata_dir / "feature_norm_stats_v2.json")

    checks: dict[str, Any] = {}
    for split_name in ("train", "val", "test"):
        feats, vlens, sub_df = raw_by_split[split_name]
        norm_feats = standardizer.transform_batch(feats, vlens)
        checks[split_name] = {
            "finite": bool(torch.isfinite(norm_feats).all().item()),
            "shape": list(norm_feats.shape),
        }
        targets = torch.tensor(sub_df[list(PRIMARY_TARGETS)].to_numpy(dtype=np.float32), dtype=torch.float32)
        totals = torch.tensor(sub_df["total"].to_numpy(dtype=np.float32), dtype=torch.float32)

        cache_path = processed_dir / f"{split_name}_features.pt"
        torch.save(
            {
                "features": norm_feats.to(dtype=torch.float16),
                "valid_lengths": vlens,
                "targets": targets,
                "totals": totals,
                "utt_ids": sub_df["utt_id"].astype(str).tolist(),
                "speaker_ids": sub_df["speaker_id"].astype(str).tolist(),
                "preprocessing": prep_cfg,
            },
            cache_path,
        )
        logger.info(f"Saved {split_name} v2 float16 cache: {cache_path.name} shape={tuple(norm_feats.shape)}")

    report = {
        "feature_shape_per_sample": [int(prep_cfg["n_mels"]) * 2 + 3, int(prep_cfg["max_frames"])],
        "extraction_diagnostics": diags,
        "post_normalization_checks": checks,
    }
    report_path = project_root / "experiments" / "results" / "preprocessing_report_v2.json"
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    logger.info(f"Stage 1 preprocessing complete. Report: {report_path}")


if __name__ == "__main__":
    main()
