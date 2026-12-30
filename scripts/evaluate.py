"""Evaluate trained checkpoints independently across the 4 targets on official test set.

Also computes a trivial train-mean reference baseline and generates cross-model
comparison reports and plots.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from pronunciation.data.dataset import SpeechFeatureDataset
from pronunciation.evaluation import PRIMARY_TARGETS, compute_regression_metrics, evaluate_checkpoint
from pronunciation.utils.config import load_project_configs
from pronunciation.utils.device import resolve_device


def _plot_model_comparison(reports: list[dict[str, Any]], out_path: Path) -> None:
    runs = [r["run_name"] for r in reports]
    x = np.arange(len(PRIMARY_TARGETS))
    width = 0.8 / max(1, len(runs))

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 4.8))
    for idx, rep in enumerate(reports):
        offset = (idx - (len(runs) - 1) / 2.0) * width
        maes = [rep["utterance_level"]["per_target"][t]["mae"] for t in PRIMARY_TARGETS]
        pccs = [rep["utterance_level"]["per_target"][t]["pearson_r"] or 0.0 for t in PRIMARY_TARGETS]
        ax1.bar(x + offset, maes, width=width, label=rep["run_name"])
        ax2.bar(x + offset, pccs, width=width, label=rep["run_name"])

    ax1.set_xticks(x)
    ax1.set_xticklabels(PRIMARY_TARGETS)
    ax1.set_ylabel("MAE (lower is better)")
    ax1.set_title("Official Test Set: Per-Target MAE")
    ax1.grid(True, axis="y", alpha=0.3)
    ax1.legend(fontsize=8)

    ax2.set_xticks(x)
    ax2.set_xticklabels(PRIMARY_TARGETS)
    ax2.set_ylabel("Pearson r (higher is better)")
    ax2.set_title("Official Test Set: Per-Target Pearson r")
    ax2.grid(True, axis="y", alpha=0.3)
    ax2.legend(fontsize=8)

    fig.tight_layout()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=150)
    plt.close(fig)


def _write_summary_markdown(
    reports: list[dict[str, Any]],
    train_mean_ref: dict[str, Any],
    out_path: Path,
) -> None:
    lines = [
        "# Official Test Set Evaluation Report (Phase 6)",
        "",
        "## 1. Per-Target Utterance-Level Results (`test`: 2,500 utterances, 125 speakers)",
        "",
        "| Model | Target | MAE | RMSE | Pearson r | Spearman rho | CCC |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for target in PRIMARY_TARGETS:
        tm = train_mean_ref["per_target"][target]
        lines.append(
            f"| `train_mean_constant` | {target} | {tm['mae']:.4f} | {tm['rmse']:.4f} | {tm['pearson_r'] if tm['pearson_r'] is not None else 'N/A'} | {tm['spearman_rho'] if tm['spearman_rho'] is not None else 'N/A'} | {tm['ccc'] if tm['ccc'] is not None else 'N/A'} |"
        )
    for rep in reports:
        for target in PRIMARY_TARGETS:
            m = rep["utterance_level"]["per_target"][target]
            lines.append(
                f"| `{rep['run_name']}` | {target} | {m['mae']:.4f} | {m['rmse']:.4f} | {m['pearson_r'] if m['pearson_r'] is not None else 'N/A'} | {m['spearman_rho'] if m['spearman_rho'] is not None else 'N/A'} | {m['ccc'] if m['ccc'] is not None else 'N/A'} |"
            )

    lines.extend(
        [
            "",
            "## 2. Speaker-Level Aggregated Results (125 Test Speakers)",
            "",
            "| Model | Accuracy PCC | Fluency PCC | Completeness MAE | Prosodic PCC | Macro MAE |",
            "| --- | ---: | ---: | ---: | ---: | ---: |",
        ]
    )
    for rep in reports:
        sp = rep["speaker_level"]["per_target"]
        lines.append(
            f"| `{rep['run_name']}` | {sp['accuracy']['pearson_r']:.4f} | {sp['fluency']['pearson_r']:.4f} | {sp['completeness']['mae']:.4f} | {sp['prosodic']['pearson_r']:.4f} | {rep['speaker_level']['macro_avg']['mae']:.4f} |"
        )

    lines.extend(
        [
            "",
            "## 3. Completeness Skew Diagnostics (`== 10.0` vs `< 10.0`)",
            "",
            "| Model | Subset | Count | True Mean | Pred Mean | MAE | RMSE |",
            "| --- | --- | ---: | ---: | ---: | ---: | ---: |",
        ]
    )
    for rep in reports:
        cd = rep["completeness_diagnostics"]
        for key in ("completeness_eq_10", "completeness_lt_10"):
            s = cd[key]
            lines.append(
                f"| `{rep['run_name']}` | {key} | {s['count']} | {s['true_mean']:.4f} | {s['pred_mean']:.4f} | {s['mae']:.4f} | {s['rmse']:.4f} |"
            )

    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Evaluate trained models on SpeechOcean762 test set.")
    parser.add_argument(
        "--runs",
        nargs="+",
        default=["supervised_baseline", "tstcc_linear_probe", "tstcc_finetune"],
        help="Run names under experiments/checkpoints/ to evaluate.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    project_root = Path(__file__).resolve().parent.parent
    cfg = load_project_configs(project_root / "configs")
    tr_cfg = cfg["training"]
    ds_cfg = cfg["dataset"]
    ev_cfg = cfg["evaluation"]

    device = resolve_device(str(tr_cfg["device"]), require_cuda=bool(tr_cfg.get("require_cuda", True)))
    processed_dir = project_root / ds_cfg["processed_root"]
    train_ds = SpeechFeatureDataset(processed_dir / "train_features.pt")
    test_ds = SpeechFeatureDataset(processed_dir / "test_features.pt")

    # Compute trivial train-mean reference baseline for honest calibration
    train_means = train_ds.targets.mean(dim=0, keepdim=True).numpy()
    y_test = test_ds.targets.numpy()
    y_const_pred = np.repeat(train_means, len(test_ds), axis=0)
    train_mean_ref = compute_regression_metrics(y_test, y_const_pred, PRIMARY_TARGETS)

    results_dir = project_root / "experiments" / "results"
    plots_dir = project_root / "experiments" / "plots"

    reports: list[dict[str, Any]] = []
    for run_name in args.runs:
        ckpt_path = project_root / "experiments" / "checkpoints" / run_name / "ckp_best.pt"
        if not ckpt_path.exists():
            raise FileNotFoundError(f"Missing checkpoint: {ckpt_path}")
        rep = evaluate_checkpoint(
            cfg=cfg,
            checkpoint_path=ckpt_path,
            dataset=test_ds,
            device=device,
            run_name=run_name,
            results_dir=results_dir,
            plots_dir=plots_dir,
            save_csv=bool(ev_cfg.get("save_predictions_csv", True)),
            save_plots=bool(ev_cfg.get("save_plots", True)),
        )
        reports.append(rep)

    comp_plot = plots_dir / "model_comparison_test.png"
    _plot_model_comparison(reports, comp_plot)

    summary_payload = {
        "train_mean_constant_baseline": train_mean_ref,
        "runs": reports,
        "comparison_plot": str(comp_plot),
    }
    (results_dir / "phase6_evaluation_summary.json").write_text(
        json.dumps(summary_payload, indent=2), encoding="utf-8"
    )
    _write_summary_markdown(reports, train_mean_ref, results_dir / "phase6_evaluation_report.md")
    print(json.dumps(summary_payload, indent=2))


if __name__ == "__main__":
    main()
