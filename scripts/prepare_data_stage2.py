"""Extract Wav2Vec2 768-d representations + CTC alignment features for Stage 2.

Saves standardized float16 caches to ``data/processed_stage2/`` and alignment
diagnostics to ``experiments/results/stage2_asr_diagnostics.json``.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import torch
from scipy.stats import pearsonr

from pronunciation.asr import Wav2Vec2Aligner
from pronunciation.data.splits import PRIMARY_TARGETS
from pronunciation.preprocessing.audio import load_and_validate_audio
from pronunciation.preprocessing.features import ChannelStandardizer, pad_or_truncate
from pronunciation.utils.device import resolve_device
from pronunciation.utils.logging import setup_logger


MAX_W2V_FRAMES = 500  # 10.0s @ 50 Hz
ALIGN_FEAT_NAMES = [
    "wer",
    "cer",
    "word_coverage",
    "ref_word_count",
    "asr_word_count",
    "mean_token_log_prob",
    "min_word_prob",
    "mean_word_prob",
    "frac_words_prob_lt_05",
    "frac_words_prob_lt_03",
    "speech_duration_sec",
    "words_per_sec",
]


def _extract_split(
    split_df: pd.DataFrame,
    raw_root: Path,
    aligner: Wav2Vec2Aligner,
) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor, dict[str, Any]]:
    n_samples = len(split_df)
    w2v_feats = torch.empty((n_samples, 768, MAX_W2V_FRAMES), dtype=torch.float16)
    valid_lengths = torch.empty((n_samples,), dtype=torch.int32)
    align_vecs = torch.empty((n_samples, len(ALIGN_FEAT_NAMES)), dtype=torch.float32)

    wers, covs, mean_lps = [], [], []
    for idx, row in enumerate(split_df.itertuples(index=False)):
        wf, info = load_and_validate_audio(
            raw_root / row.wav_relpath,
            target_sr=16000,
            mono=True,
            peak_normalize=False,
        )
        hid, lp = aligner.extract_embeddings_and_emissions(wf)
        res = aligner.align_and_score(lp, row.text, info["duration_sec"])

        # hid is (T_50hz, 768) -> transpose to (768, T_50hz)
        framed, vlen, _, _ = pad_or_truncate(hid.transpose(0, 1).cpu(), max_frames=MAX_W2V_FRAMES, pad_value=0.0)
        w2v_feats[idx] = framed.to(dtype=torch.float16)
        valid_lengths[idx] = vlen
        align_vecs[idx] = torch.tensor(res.alignment_vector, dtype=torch.float32)

        wers.append(res.wer)
        covs.append(res.word_coverage)
        mean_lps.append(res.mean_token_log_prob)

    # Check univariate correlation of alignment features with accuracy and completeness
    acc_np = split_df["accuracy"].to_numpy(dtype=np.float64)
    comp_np = split_df["completeness"].to_numpy(dtype=np.float64)
    align_np = align_vecs.numpy()
    corr_acc = {}
    corr_comp = {}
    for j, name in enumerate(ALIGN_FEAT_NAMES):
        col = align_np[:, j]
        corr_acc[name] = round(float(pearsonr(col, acc_np)[0]), 4) if np.std(col) > 1e-9 else None
        corr_comp[name] = round(float(pearsonr(col, comp_np)[0]), 4) if (np.std(col) > 1e-9 and np.std(comp_np) > 1e-9) else None

    diag = {
        "utterances": n_samples,
        "mean_wer": round(float(np.mean(wers)), 4),
        "mean_word_coverage": round(float(np.mean(covs)), 4),
        "mean_token_log_prob": round(float(np.mean(mean_lps)), 4),
        "corr_with_accuracy": corr_acc,
        "corr_with_completeness": corr_comp,
    }
    return w2v_feats, valid_lengths, align_vecs, diag


def main() -> None:
    project_root = Path(__file__).resolve().parent.parent
    logger = setup_logger("prepare_data_stage2", log_file=project_root / "experiments" / "logs" / "prepare_data_stage2.log")
    device = resolve_device("cuda", require_cuda=True)

    raw_root = project_root / "data" / "speechocean762"
    splits_dir = project_root / "data" / "splits"
    metadata_dir = project_root / "data" / "metadata"
    out_dir = project_root / "data" / "processed_stage2"
    out_dir.mkdir(parents=True, exist_ok=True)

    aligner = Wav2Vec2Aligner(project_root / "data" / "cache" / "torch_hub", device=device)

    raw_splits: dict[str, tuple[torch.Tensor, torch.Tensor, torch.Tensor, pd.DataFrame]] = {}
    diags: dict[str, Any] = {}
    for split_name in ("train", "val", "test"):
        sub_df = pd.read_csv(splits_dir / f"{split_name}.csv")
        logger.info(f"Extracting Wav2Vec2 + CTC alignment for '{split_name}' ({len(sub_df)} utts)...")
        w2v, vlens, avec, diag = _extract_split(sub_df, raw_root, aligner)
        raw_splits[split_name] = (w2v, vlens, avec, sub_df)
        diags[split_name] = diag

    logger.info("Fitting train-only ChannelStandardizer (768-d) and alignment scaler (12-d)...")
    tr_w2v, tr_vlens, tr_avec, _ = raw_splits["train"]
    w2v_scaler = ChannelStandardizer(eps=1e-6).fit(
        (tr_w2v[i].float() for i in range(tr_w2v.shape[0])),
        [int(x) for x in tr_vlens.tolist()],
    )
    w2v_scaler.save(metadata_dir / "stage2_w2v_norm_stats.json")

    align_mean = tr_avec.mean(dim=0)
    align_std = tr_avec.std(dim=0).clamp(min=1e-6)
    (metadata_dir / "stage2_align_norm_stats.json").write_text(
        json.dumps(
            {
                "names": ALIGN_FEAT_NAMES,
                "mean": [round(float(x), 8) for x in align_mean.tolist()],
                "std": [round(float(x), 8) for x in align_std.tolist()],
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    for split_name in ("train", "val", "test"):
        w2v, vlens, avec, sub_df = raw_splits[split_name]
        # Transform in chunks to keep RAM usage low
        for i in range(w2v.shape[0]):
            norm_i = w2v_scaler.transform(w2v[i].float(), int(vlens[i].item()))
            w2v[i] = norm_i.to(dtype=torch.float16)
        norm_avec = (avec - align_mean.unsqueeze(0)) / align_std.unsqueeze(0)

        targets = torch.tensor(sub_df[list(PRIMARY_TARGETS)].to_numpy(dtype=np.float32), dtype=torch.float32)
        totals = torch.tensor(sub_df["total"].to_numpy(dtype=np.float32), dtype=torch.float32)

        cache_path = out_dir / f"{split_name}_features.pt"
        torch.save(
            {
                "features": w2v,
                "valid_lengths": vlens,
                "align_features": norm_avec,
                "targets": targets,
                "totals": totals,
                "utt_ids": sub_df["utt_id"].astype(str).tolist(),
                "speaker_ids": sub_df["speaker_id"].astype(str).tolist(),
            },
            cache_path,
        )
        logger.info(f"Saved Stage 2 cache {cache_path.name}: features={tuple(w2v.shape)}, align={tuple(norm_avec.shape)}")

    diag_path = project_root / "experiments" / "results" / "stage2_asr_diagnostics.json"
    diag_path.write_text(json.dumps(diags, indent=2), encoding="utf-8")
    logger.info(f"Stage 2 extraction complete. Diagnostics: {diag_path}")


if __name__ == "__main__":
    main()
