"""Test-set evaluation, subgroup diagnostics, metadata correlation, and visualizations."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import torch
from scipy.stats import pearsonr
from torch.utils.data import DataLoader

from pronunciation.data.dataset import SpeechFeatureDataset
from pronunciation.evaluation.metrics import PRIMARY_TARGETS, compute_regression_metrics
from pronunciation.models import (
    PronunciationTSTCC,
    build_cnn_bigru_from_configs,
    build_model_from_configs,
    build_w2v2_fusion_from_configs,
)


@torch.no_grad()
def predict_dataset(
    model: torch.nn.Module,
    dataset: SpeechFeatureDataset,
    device: torch.device,
    batch_size: int = 64,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Run deterministic inference on ``dataset`` and return ``(y_true, y_pred, totals)``."""
    loader = DataLoader(dataset, batch_size=batch_size, shuffle=False, drop_last=False, num_workers=0)
    model.eval()
    trues, preds, totals = [], [], []
    for batch in loader:
        feats = batch["features"].to(device, non_blocking=True)
        valid_mask = batch["valid_mask"].to(device, non_blocking=True)
        if "align_features" in batch and getattr(model, "supports_align_features", False):
            align_feats = batch["align_features"].to(device, non_blocking=True)
            out_preds, _, _ = model(feats, valid_mask=valid_mask, align_features=align_feats)
        else:
            out_preds, _, _ = model(feats, valid_mask=valid_mask)
        trues.append(batch["targets"].numpy())
        preds.append(out_preds.detach().cpu().numpy())
        totals.append(batch["total"].numpy())
    return (
        np.concatenate(trues, axis=0),
        np.concatenate(preds, axis=0),
        np.concatenate(totals, axis=0),
    )


def compute_completeness_diagnostics(y_true: np.ndarray, y_pred: np.ndarray) -> dict[str, Any]:
    """Inspect model behavior separately on completeness==10 vs completeness<10."""
    comp_idx = PRIMARY_TARGETS.index("completeness")
    t = y_true[:, comp_idx]
    p = y_pred[:, comp_idx]
    lt_mask = t < 10.0
    eq_mask = ~lt_mask

    def _sub_stats(mask: np.ndarray) -> dict[str, Any]:
        if not np.any(mask):
            return {"count": 0}
        err = p[mask] - t[mask]
        return {
            "count": int(np.sum(mask)),
            "true_mean": round(float(np.mean(t[mask])), 4),
            "pred_mean": round(float(np.mean(p[mask])), 4),
            "mae": round(float(np.mean(np.abs(err))), 4),
            "rmse": round(float(np.sqrt(np.mean(err**2))), 4),
        }

    return {
        "completeness_eq_10": _sub_stats(eq_mask),
        "completeness_lt_10": _sub_stats(lt_mask),
    }


def compute_speaker_level_metrics(
    speaker_ids: list[str], y_true: np.ndarray, y_pred: np.ndarray
) -> dict[str, Any]:
    """Aggregate utterance scores by speaker_id and evaluate per-target metrics."""
    df_t = pd.DataFrame(y_true, columns=list(PRIMARY_TARGETS))
    df_t["speaker_id"] = speaker_ids
    df_p = pd.DataFrame(y_pred, columns=list(PRIMARY_TARGETS))
    df_p["speaker_id"] = speaker_ids

    spk_true = df_t.groupby("speaker_id", sort=True).mean().to_numpy()
    spk_pred = df_p.groupby("speaker_id", sort=True).mean().to_numpy()
    res = compute_regression_metrics(spk_true, spk_pred, PRIMARY_TARGETS)
    res["num_speakers"] = int(spk_true.shape[0])
    return res


def compute_total_metadata_correlations(
    y_true: np.ndarray, y_pred: np.ndarray, totals: np.ndarray
) -> dict[str, Any]:
    """Evaluate correlation between each target (true & pred) and preserved ``total`` metadata."""
    out: dict[str, Any] = {"true_vs_total_pcc": {}, "pred_vs_total_pcc": {}}
    for idx, name in enumerate(PRIMARY_TARGETS):
        rt = pearsonr(y_true[:, idx], totals)[0] if np.std(y_true[:, idx]) > 1e-12 else np.nan
        rp = pearsonr(y_pred[:, idx], totals)[0] if np.std(y_pred[:, idx]) > 1e-12 else np.nan
        out["true_vs_total_pcc"][name] = None if not np.isfinite(rt) else round(float(rt), 6)
        out["pred_vs_total_pcc"][name] = None if not np.isfinite(rp) else round(float(rp), 6)
    pred_mean4 = np.mean(y_pred, axis=1)
    rm = pearsonr(pred_mean4, totals)[0] if np.std(pred_mean4) > 1e-12 else np.nan
    out["pred_mean4_vs_total_pcc"] = None if not np.isfinite(rm) else round(float(rm), 6)
    return out


def generate_evaluation_plots(
    y_true: np.ndarray, y_pred: np.ndarray, plots_dir: Path, run_name: str
) -> list[str]:
    """Save pred-vs-true, residual, and error-distribution plots for the 4 targets."""
    plots_dir.mkdir(parents=True, exist_ok=True)
    saved: list[str] = []

    # 1. Prediction vs Ground-Truth scatter
    fig, axes = plt.subplots(2, 2, figsize=(10, 8))
    for idx, name in enumerate(PRIMARY_TARGETS):
        ax = axes.flatten()[idx]
        t, p = y_true[:, idx], y_pred[:, idx]
        ax.scatter(t, p, alpha=0.25, s=12, color="#2b6cb0")
        lims = [min(0.0, float(t.min()), float(p.min())), max(10.0, float(t.max()), float(p.max()))]
        ax.plot(lims, lims, "r--", linewidth=1.2, label="y = x")
        ax.set_xlim(lims)
        ax.set_ylim(lims)
        ax.set_title(f"{name}: Pred vs True ({run_name})")
        ax.set_xlabel("Ground Truth")
        ax.set_ylabel("Prediction")
        ax.grid(True, alpha=0.25)
    fig.tight_layout()
    p1 = plots_dir / f"{run_name}_pred_vs_true.png"
    fig.savefig(p1, dpi=150)
    plt.close(fig)
    saved.append(str(p1))

    # 2. Residual plot (pred - true vs true)
    fig, axes = plt.subplots(2, 2, figsize=(10, 8))
    for idx, name in enumerate(PRIMARY_TARGETS):
        ax = axes.flatten()[idx]
        t, res = y_true[:, idx], y_pred[:, idx] - y_true[:, idx]
        ax.scatter(t, res, alpha=0.25, s=12, color="#c05621")
        ax.axhline(0.0, color="black", linestyle="--", linewidth=1.0)
        ax.set_title(f"{name}: Residuals (Pred - True)")
        ax.set_xlabel("Ground Truth")
        ax.set_ylabel("Residual")
        ax.grid(True, alpha=0.25)
    fig.tight_layout()
    p2 = plots_dir / f"{run_name}_residuals.png"
    fig.savefig(p2, dpi=150)
    plt.close(fig)
    saved.append(str(p2))

    # 3. Error distribution histograms
    fig, axes = plt.subplots(2, 2, figsize=(10, 8))
    for idx, name in enumerate(PRIMARY_TARGETS):
        ax = axes.flatten()[idx]
        err = y_pred[:, idx] - y_true[:, idx]
        ax.hist(err, bins=35, color="#2f855a", alpha=0.75, edgecolor="white")
        ax.axvline(0.0, color="black", linestyle="--", linewidth=1.0)
        ax.set_title(f"{name}: Error Distribution (MAE={np.mean(np.abs(err)):.3f})")
        ax.set_xlabel("Pred - True")
        ax.set_ylabel("Count")
        ax.grid(True, alpha=0.25)
    fig.tight_layout()
    p3 = plots_dir / f"{run_name}_error_dist.png"
    fig.savefig(p3, dpi=150)
    plt.close(fig)
    saved.append(str(p3))

    return saved


def evaluate_checkpoint(
    cfg: dict[str, Any],
    checkpoint_path: str | Path,
    dataset: SpeechFeatureDataset,
    device: torch.device,
    run_name: str,
    results_dir: Path,
    plots_dir: Path,
    save_csv: bool = True,
    save_plots: bool = True,
) -> dict[str, Any]:
    """Load checkpoint, run test evaluation, save CSV/plots/JSON, and return report."""
    ckpt_file = Path(checkpoint_path)
    ckpt = torch.load(ckpt_file, map_location=device, weights_only=False)
    run_cfg_path = ckpt_file.parent / "run_config.json"
    arch = "ts_tcc"
    effective_cfg = cfg
    if run_cfg_path.exists():
        run_cfg = json.loads(run_cfg_path.read_text(encoding="utf-8"))
        arch = str(run_cfg.get("arch", "ts_tcc"))
        if isinstance(run_cfg.get("configs"), dict):
            effective_cfg = run_cfg["configs"]
    if arch == "cnn_bigru":
        model: torch.nn.Module = build_cnn_bigru_from_configs(effective_cfg).to(device)
    elif arch == "w2v2_fusion":
        model = build_w2v2_fusion_from_configs(effective_cfg).to(device)
    else:
        model = build_model_from_configs(effective_cfg).to(device)
    model.load_state_dict(ckpt["model_state_dict"])

    y_true, y_pred, totals = predict_dataset(model, dataset, device=device)
    metrics = compute_regression_metrics(y_true, y_pred, PRIMARY_TARGETS)
    comp_diag = compute_completeness_diagnostics(y_true, y_pred)
    spk_metrics = compute_speaker_level_metrics(dataset.speaker_ids, y_true, y_pred)
    total_corr = compute_total_metadata_correlations(y_true, y_pred, totals)

    run_results_dir = results_dir / run_name
    run_results_dir.mkdir(parents=True, exist_ok=True)

    csv_path = None
    if save_csv:
        df_out = pd.DataFrame(
            {
                "utt_id": dataset.utt_ids,
                "speaker_id": dataset.speaker_ids,
                "total_metadata": totals,
            }
        )
        for idx, name in enumerate(PRIMARY_TARGETS):
            df_out[f"true_{name}"] = y_true[:, idx]
            df_out[f"pred_{name}"] = y_pred[:, idx]
            df_out[f"err_{name}"] = y_pred[:, idx] - y_true[:, idx]
        csv_file = run_results_dir / "test_predictions.csv"
        df_out.to_csv(csv_file, index=False)
        csv_path = str(csv_file)

    plot_files: list[str] = []
    if save_plots:
        plot_files = generate_evaluation_plots(y_true, y_pred, plots_dir / run_name, run_name)

    report = {
        "run_name": run_name,
        "checkpoint_path": str(checkpoint_path),
        "checkpoint_epoch": ckpt.get("epoch"),
        "num_utterances": len(dataset),
        "utterance_level": metrics,
        "speaker_level": spk_metrics,
        "completeness_diagnostics": comp_diag,
        "total_metadata_correlations": total_corr,
        "predictions_csv": csv_path,
        "plots": plot_files,
    }
    (run_results_dir / "test_evaluation.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report
