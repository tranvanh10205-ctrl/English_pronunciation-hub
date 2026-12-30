"""Per-target regression metrics with constant-target edge-case handling."""

from __future__ import annotations

from typing import Any, Sequence

import numpy as np
from scipy.stats import pearsonr, spearmanr


PRIMARY_TARGETS = ("accuracy", "fluency", "completeness", "prosodic")


def _safe_pearson(y_true: np.ndarray, y_pred: np.ndarray) -> float | None:
    if np.std(y_true) < 1e-12 or np.std(y_pred) < 1e-12:
        return None
    r, _ = pearsonr(y_true, y_pred)
    return None if not np.isfinite(r) else round(float(r), 6)


def _safe_spearman(y_true: np.ndarray, y_pred: np.ndarray) -> float | None:
    if np.std(y_true) < 1e-12 or np.std(y_pred) < 1e-12:
        return None
    rho, _ = spearmanr(y_true, y_pred)
    return None if not np.isfinite(rho) else round(float(rho), 6)


def _safe_ccc(y_true: np.ndarray, y_pred: np.ndarray) -> float | None:
    var_t = float(np.var(y_true))
    var_p = float(np.var(y_pred))
    if var_t < 1e-12 or var_p < 1e-12:
        return None
    mean_t = float(np.mean(y_true))
    mean_p = float(np.mean(y_pred))
    cov = float(np.mean((y_true - mean_t) * (y_pred - mean_p)))
    denom = var_t + var_p + (mean_t - mean_p) ** 2
    if denom < 1e-12:
        return None
    return round(float((2.0 * cov) / denom), 6)


def compute_regression_metrics(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    target_names: Sequence[str] = PRIMARY_TARGETS,
) -> dict[str, Any]:
    """Compute MAE, RMSE, Pearson r, Spearman rho, and CCC per target."""
    yt = np.asarray(y_true, dtype=np.float64)
    yp = np.asarray(y_pred, dtype=np.float64)
    if yt.shape != yp.shape or yt.ndim != 2 or yt.shape[1] != len(target_names):
        raise ValueError(f"Expected (N, {len(target_names)}) arrays, got {yt.shape} and {yp.shape}")

    per_target: dict[str, dict[str, Any]] = {}
    maes, rmses, pccs = [], [], []

    for idx, name in enumerate(target_names):
        t = yt[:, idx]
        p = yp[:, idx]
        err = p - t
        mae = float(np.mean(np.abs(err)))
        rmse = float(np.sqrt(np.mean(err**2)))
        pcc = _safe_pearson(t, p)
        spc = _safe_spearman(t, p)
        ccc = _safe_ccc(t, p)

        per_target[name] = {
            "mae": round(mae, 6),
            "rmse": round(rmse, 6),
            "pearson_r": pcc,
            "spearman_rho": spc,
            "ccc": ccc,
            "true_std": round(float(np.std(t)), 6),
            "pred_std": round(float(np.std(p)), 6),
        }
        maes.append(mae)
        rmses.append(rmse)
        if pcc is not None:
            pccs.append(pcc)

    return {
        "per_target": per_target,
        "macro_avg": {
            "mae": round(float(np.mean(maes)), 6),
            "rmse": round(float(np.mean(rmses)), 6),
            "pearson_r_valid_mean": round(float(np.mean(pccs)), 6) if pccs else None,
        },
    }
