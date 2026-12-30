"""Evaluate Stage 2 Wav2Vec2+TS-TCC+Alignment models on official test set vs Phase 7/Stage 1."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
from sklearn.linear_model import Ridge

from pronunciation.data.dataset import SpeechFeatureDataset
from pronunciation.evaluation import (
    PRIMARY_TARGETS,
    compute_completeness_diagnostics,
    compute_regression_metrics,
    evaluate_checkpoint,
)
from pronunciation.utils.config import load_project_configs
from pronunciation.utils.device import resolve_device


STAGE2_RUNS = [
    "stage2_w2v2_supervised_fusion",
    "stage2_w2v2_tstcc_finetune",
]

COMPARE_RUNS = [
    "tstcc_finetune_mse",
    "cnn_bigru_baseline",
    "stage1_tstcc_bigru_cccmse",
    "stage1_supervised_bigru_cccmse",
    "stage2_w2v2_supervised_fusion",
    "stage2_w2v2_tstcc_finetune",
]


def _evaluate_dedicated_completeness_head(
    processed_dir: Path,
    results_dir: Path,
) -> dict[str, Any]:
    """Fit a sample-weighted Ridge completeness head strictly on train 12-d CTC alignment features."""
    train_ds = SpeechFeatureDataset(processed_dir / "train_features.pt")
    val_ds = SpeechFeatureDataset(processed_dir / "val_features.pt")
    test_ds = SpeechFeatureDataset(processed_dir / "test_features.pt")

    assert train_ds.align_features is not None and val_ds.align_features is not None and test_ds.align_features is not None
    x_tr = train_ds.align_features.numpy()
    y_tr = train_ds.targets[:, 2].numpy()
    x_va = val_ds.align_features.numpy()
    y_va = val_ds.targets[:, 2].numpy()
    x_te = test_ds.align_features.numpy()
    y_te = test_ds.targets[:, 2].numpy()

    # Upweight rare <10.0 completeness examples strictly on train, pick alpha & weight on val
    best_cfg = (10.0, 20.0)
    best_score = float("inf")
    for w_rare in (5.0, 15.0, 30.0):
        weights = np.where(y_tr < 10.0, w_rare, 1.0)
        for alpha in (1.0, 10.0, 50.0, 200.0):
            reg = Ridge(alpha=alpha).fit(x_tr, y_tr, sample_weight=weights)
            pred_va = np.clip(reg.predict(x_va), 0.0, 10.0)
            mae_va = float(np.mean(np.abs(pred_va - y_va)))
            # Balanced val criterion: overall MAE + 0.1 * rare MAE
            rare_mask = y_va < 10.0
            rare_mae = float(np.mean(np.abs(pred_va[rare_mask] - y_va[rare_mask]))) if np.any(rare_mask) else 0.0
            score = mae_va + 0.1 * rare_mae
            if score < best_score:
                best_score = score
                best_cfg = (w_rare, alpha)

    w_rare_best, alpha_best = best_cfg
    final_reg = Ridge(alpha=alpha_best).fit(x_tr, y_tr, sample_weight=np.where(y_tr < 10.0, w_rare_best, 1.0))
    pred_te = np.clip(final_reg.predict(x_te), 0.0, 10.0)

    # Build 4-col arrays just to reuse compute_completeness_diagnostics & compute_regression_metrics
    yt_4 = test_ds.targets.numpy().copy()
    yp_4 = yt_4.copy()
    yp_4[:, 2] = pred_te
    metrics_4 = compute_regression_metrics(yt_4, yp_4, PRIMARY_TARGETS)
    comp_diag = compute_completeness_diagnostics(yt_4, yp_4)

    out = {
        "best_rare_weight": w_rare_best,
        "best_alpha": alpha_best,
        "completeness_metrics": metrics_4["per_target"]["completeness"],
        "completeness_diagnostics": comp_diag,
    }
    (results_dir / "stage2_dedicated_completeness.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    return out


def main() -> None:
    project_root = Path(__file__).resolve().parent.parent
    cfg = load_project_configs(
        project_root / "configs",
        override_path=project_root / "configs" / "stage2_w2v2.yaml",
    )
    device = resolve_device(str(cfg["training"]["device"]), require_cuda=True)
    processed_dir = project_root / cfg["dataset"]["processed_root"]
    test_ds = SpeechFeatureDataset(processed_dir / "test_features.pt")

    results_dir = project_root / "experiments" / "results"
    plots_dir = project_root / "experiments" / "plots"

    for run_name in STAGE2_RUNS:
        ckpt_path = project_root / "experiments" / "checkpoints" / run_name / "ckp_best.pt"
        evaluate_checkpoint(
            cfg=cfg,
            checkpoint_path=ckpt_path,
            dataset=test_ds,
            device=device,
            run_name=run_name,
            results_dir=results_dir,
            plots_dir=plots_dir,
            save_csv=True,
            save_plots=True,
        )

    comp_head = _evaluate_dedicated_completeness_head(processed_dir, results_dir)

    all_reports: dict[str, dict[str, Any]] = {}
    for name in COMPARE_RUNS:
        all_reports[name] = json.loads((results_dir / name / "test_evaluation.json").read_text(encoding="utf-8"))

    lines = [
        "# Stage 2 Evaluation vs Stage 1 & Phase 7 (Official Test Set, N=2,500)",
        "",
        "## 1. Utterance-Level Comparison",
        "",
        "| Run | Macro MAE | Acc MAE / PCC / CCC | Flu MAE / PCC / CCC | Pro MAE / PCC / CCC | Comp MAE / PCC |",
        "| --- | ---: | --- | --- | --- | --- |",
    ]
    for name in COMPARE_RUNS:
        ut = all_reports[name]["utterance_level"]
        pt = ut["per_target"]
        comp_pcc = pt["completeness"]["pearson_r"]
        comp_pcc_str = f"{comp_pcc:.4f}" if comp_pcc is not None else "N/A"
        lines.append(
            f"| `{name}` | {ut['macro_avg']['mae']:.4f} | "
            f"{pt['accuracy']['mae']:.4f} / {pt['accuracy']['pearson_r']:.4f} / {pt['accuracy']['ccc']:.4f} | "
            f"{pt['fluency']['mae']:.4f} / {pt['fluency']['pearson_r']:.4f} / {pt['fluency']['ccc']:.4f} | "
            f"{pt['prosodic']['mae']:.4f} / {pt['prosodic']['pearson_r']:.4f} / {pt['prosodic']['ccc']:.4f} | "
            f"{pt['completeness']['mae']:.4f} / {comp_pcc_str} |"
        )

    lines.extend(
        [
            "",
            "## 2. Speaker-Level Comparison (125 Test Speakers)",
            "",
            "| Run | Macro MAE | Spk Acc PCC | Spk Flu PCC | Spk Pro PCC |",
            "| --- | ---: | ---: | ---: | ---: |",
        ]
    )
    for name in COMPARE_RUNS:
        sp = all_reports[name]["speaker_level"]
        sp_pt = sp["per_target"]
        lines.append(
            f"| `{name}` | {sp['macro_avg']['mae']:.4f} | {sp_pt['accuracy']['pearson_r']:.4f} | "
            f"{sp_pt['fluency']['pearson_r']:.4f} | {sp_pt['prosodic']['pearson_r']:.4f} |"
        )

    cm = comp_head["completeness_metrics"]
    cd = comp_head["completeness_diagnostics"]
    lines.extend(
        [
            "",
            "## 3. Dedicated Sample-Weighted CTC Completeness Head (`12-d` Alignment Features)",
            f"- Best val config: `rare_weight={comp_head['best_rare_weight']}`, `alpha={comp_head['best_alpha']}`",
            f"- Test overall: MAE=`{cm['mae']:.4f}`, RMSE=`{cm['rmse']:.4f}`, PCC=`{cm['pearson_r']}`, Spearman=`{cm['spearman_rho']}`",
            f"- `completeness == 10.0` (n={cd['completeness_eq_10']['count']}): pred_mean=`{cd['completeness_eq_10']['pred_mean']}`, MAE=`{cd['completeness_eq_10']['mae']}`",
            f"- `completeness < 10.0` (n={cd['completeness_lt_10']['count']}, true_mean=`{cd['completeness_lt_10']['true_mean']}`): pred_mean=`{cd['completeness_lt_10']['pred_mean']}`, MAE=`{cd['completeness_lt_10']['mae']}`, RMSE=`{cd['completeness_lt_10']['rmse']}`",
        ]
    )

    out_md = results_dir / "stage2_comparison.md"
    out_md.write_text("\n".join(lines) + "\n", encoding="utf-8")
    (results_dir / "stage2_comparison.json").write_text(json.dumps(all_reports, indent=2), encoding="utf-8")
    print(out_md.read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
