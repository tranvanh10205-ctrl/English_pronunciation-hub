"""Classical acoustic baseline: valid-frame log-Mel summary stats + Ridge regression."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler

from pronunciation.data.dataset import SpeechFeatureDataset
from pronunciation.evaluation import (
    PRIMARY_TARGETS,
    compute_completeness_diagnostics,
    compute_regression_metrics,
    compute_speaker_level_metrics,
    compute_total_metadata_correlations,
)


def extract_utterance_summary_features(ds: SpeechFeatureDataset) -> np.ndarray:
    """Compute valid-frame mean & std across 80 Mel bins plus valid frame count."""
    feats = ds.features.numpy()
    vlens = ds.valid_lengths.numpy()
    rows = np.empty((len(ds), feats.shape[1] * 2 + 1), dtype=np.float64)
    for idx in range(len(ds)):
        v = int(vlens[idx])
        sl = feats[idx, :, :v]
        rows[idx, :80] = sl.mean(axis=1)
        rows[idx, 80:160] = sl.std(axis=1)
        rows[idx, 160] = float(v)
    return rows


def main() -> None:
    project_root = Path(__file__).resolve().parent.parent
    processed_dir = project_root / "data" / "processed"
    train_ds = SpeechFeatureDataset(processed_dir / "train_features.pt")
    val_ds = SpeechFeatureDataset(processed_dir / "val_features.pt")
    test_ds = SpeechFeatureDataset(processed_dir / "test_features.pt")

    x_tr = extract_utterance_summary_features(train_ds)
    x_va = extract_utterance_summary_features(val_ds)
    x_te = extract_utterance_summary_features(test_ds)

    scaler = StandardScaler().fit(x_tr)
    x_tr_s = scaler.transform(x_tr)
    x_va_s = scaler.transform(x_va)
    x_te_s = scaler.transform(x_te)

    y_tr = train_ds.targets.numpy()
    y_va = val_ds.targets.numpy()
    y_te = test_ds.targets.numpy()

    best_alpha = 1.0
    best_val_mae = float("inf")
    for alpha in (0.1, 1.0, 10.0, 50.0, 100.0, 300.0, 1000.0):
        reg = Ridge(alpha=alpha).fit(x_tr_s, y_tr)
        val_pred = reg.predict(x_va_s)
        val_mae = compute_regression_metrics(y_va, val_pred, PRIMARY_TARGETS)["macro_avg"]["mae"]
        if val_mae < best_val_mae:
            best_val_mae = val_mae
            best_alpha = alpha

    final_reg = Ridge(alpha=best_alpha).fit(x_tr_s, y_tr)
    y_pred = final_reg.predict(x_te_s)

    report: dict[str, Any] = {
        "run_name": "ridge_acoustic_baseline",
        "best_alpha_val": best_alpha,
        "best_val_macro_mae": best_val_mae,
        "num_utterances": len(test_ds),
        "utterance_level": compute_regression_metrics(y_te, y_pred, PRIMARY_TARGETS),
        "speaker_level": compute_speaker_level_metrics(test_ds.speaker_ids, y_te, y_pred),
        "completeness_diagnostics": compute_completeness_diagnostics(y_te, y_pred),
        "total_metadata_correlations": compute_total_metadata_correlations(
            y_te, y_pred, test_ds.totals.numpy()
        ),
    }
    out_dir = project_root / "experiments" / "results" / "ridge_acoustic_baseline"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "test_evaluation.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
