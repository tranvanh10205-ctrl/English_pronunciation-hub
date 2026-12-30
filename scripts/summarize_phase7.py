"""Evaluate all Phase 7 baselines/ablations on official test set and build summary."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from pronunciation.data.dataset import SpeechFeatureDataset
from pronunciation.evaluation import PRIMARY_TARGETS, evaluate_checkpoint
from pronunciation.utils.config import load_project_configs
from pronunciation.utils.device import resolve_device


PHASE7_NN_RUNS = [
    "random_init_baseline",
    "cnn_bigru_baseline",
    "tstcc_finetune_mse",
    "tstcc_finetune_l1",
    "tstcc_tc_only_finetune",
    "tstcc_cc_only_finetune",
]

ALL_REPORT_ORDER = [
    "ridge_acoustic_baseline",
    "random_init_baseline",
    "supervised_baseline",
    "cnn_bigru_baseline",
    "tstcc_linear_probe",
    "tstcc_tc_only_finetune",
    "tstcc_cc_only_finetune",
    "tstcc_finetune",
    "tstcc_finetune_mse",
    "tstcc_finetune_l1",
]


def _plot_ablation_comparison(reports_by_name: dict[str, dict[str, Any]], out_path: Path) -> None:
    names = [n for n in ALL_REPORT_ORDER if n in reports_by_name]
    y_pos = np.arange(len(names))

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5.8))
    acc_pcc = [reports_by_name[n]["utterance_level"]["per_target"]["accuracy"]["pearson_r"] or 0.0 for n in names]
    flu_pcc = [reports_by_name[n]["utterance_level"]["per_target"]["fluency"]["pearson_r"] or 0.0 for n in names]
    pro_pcc = [reports_by_name[n]["utterance_level"]["per_target"]["prosodic"]["pearson_r"] or 0.0 for n in names]

    h = 0.26
    ax1.barh(y_pos - h, acc_pcc, height=h, label="accuracy")
    ax1.barh(y_pos, flu_pcc, height=h, label="fluency")
    ax1.barh(y_pos + h, pro_pcc, height=h, label="prosodic")
    ax1.set_yticks(y_pos)
    ax1.set_yticklabels(names, fontsize=8)
    ax1.invert_yaxis()
    ax1.set_xlabel("Test Utterance Pearson r (higher is better)")
    ax1.set_title("Baselines & Ablations: Test Pearson r")
    ax1.grid(True, axis="x", alpha=0.3)
    ax1.legend(fontsize=8)

    macro_mae = [reports_by_name[n]["utterance_level"]["macro_avg"]["mae"] for n in names]
    ax2.barh(y_pos, macro_mae, color="#2b6cb0", alpha=0.85)
    ax2.set_yticks(y_pos)
    ax2.set_yticklabels(names, fontsize=8)
    ax2.invert_yaxis()
    ax2.set_xlabel("Test Macro MAE across 4 targets (lower is better)")
    ax2.set_title("Baselines & Ablations: Test Macro MAE")
    ax2.grid(True, axis="x", alpha=0.3)

    fig.tight_layout()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=150)
    plt.close(fig)


def _write_markdown(
    reports_by_name: dict[str, dict[str, Any]],
    val_summaries: dict[str, dict[str, Any]],
    out_path: Path,
) -> None:
    lines = [
        "# Phase 7: Baseline Comparisons & Controlled Ablation Report",
        "",
        "## 1. Utterance-Level Official Test Set Comparison (`N = 2,500`, `125` unseen speakers)",
        "",
        "| Run | Val Macro MAE | Test Macro MAE | Acc MAE / PCC | Flu MAE / PCC | Comp MAE | Pro MAE / PCC |",
        "| --- | ---: | ---: | --- | --- | ---: | --- |",
    ]
    for name in ALL_REPORT_ORDER:
        rep = reports_by_name[name]
        ut = rep["utterance_level"]
        pt = ut["per_target"]
        if name in val_summaries:
            val_mae = f"{val_summaries[name]['best_val_metrics']['macro_avg']['mae']:.4f}"
        elif "best_val_macro_mae" in rep:
            val_mae = f"{rep['best_val_macro_mae']:.4f}"
        else:
            val_mae = "N/A"
        lines.append(
            f"| `{name}` | {val_mae} | {ut['macro_avg']['mae']:.4f} | "
            f"{pt['accuracy']['mae']:.4f} / {pt['accuracy']['pearson_r']:.4f} | "
            f"{pt['fluency']['mae']:.4f} / {pt['fluency']['pearson_r']:.4f} | "
            f"{pt['completeness']['mae']:.4f} | "
            f"{pt['prosodic']['mae']:.4f} / {pt['prosodic']['pearson_r']:.4f} |"
        )

    lines.extend(
        [
            "",
            "## 2. Speaker-Level Official Test Set Comparison (`125` speakers)",
            "",
            "| Run | Macro MAE | Accuracy PCC | Fluency PCC | Prosodic PCC |",
            "| --- | ---: | ---: | ---: | ---: |",
        ]
    )
    for name in ALL_REPORT_ORDER:
        sp = reports_by_name[name]["speaker_level"]
        spt = sp["per_target"]
        lines.append(
            f"| `{name}` | {sp['macro_avg']['mae']:.4f} | "
            f"{spt['accuracy']['pearson_r']:.4f} | {spt['fluency']['pearson_r']:.4f} | "
            f"{spt['prosodic']['pearson_r']:.4f} |"
        )

    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    project_root = Path(__file__).resolve().parent.parent
    cfg = load_project_configs(project_root / "configs")
    device = resolve_device(str(cfg["training"]["device"]), require_cuda=bool(cfg["training"].get("require_cuda", True)))
    test_ds = SpeechFeatureDataset(project_root / cfg["dataset"]["processed_root"] / "test_features.pt")

    results_dir = project_root / "experiments" / "results"
    plots_dir = project_root / "experiments" / "plots"

    for run_name in PHASE7_NN_RUNS:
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

    reports_by_name: dict[str, dict[str, Any]] = {}
    val_summaries: dict[str, dict[str, Any]] = {}
    for name in ALL_REPORT_ORDER:
        eval_file = results_dir / name / "test_evaluation.json"
        reports_by_name[name] = json.loads(eval_file.read_text(encoding="utf-8"))
        sum_file = project_root / "experiments" / "checkpoints" / name / "summary.json"
        if sum_file.exists():
            val_summaries[name] = json.loads(sum_file.read_text(encoding="utf-8"))

    comp_plot = plots_dir / "phase7_ablation_comparison.png"
    _plot_ablation_comparison(reports_by_name, comp_plot)
    _write_markdown(reports_by_name, val_summaries, results_dir / "phase7_ablation_report.md")

    summary_json = {
        "runs": {k: reports_by_name[k] for k in ALL_REPORT_ORDER},
        "comparison_plot": str(comp_plot),
    }
    (results_dir / "phase7_ablation_summary.json").write_text(json.dumps(summary_json, indent=2), encoding="utf-8")
    print(f"Phase 7 summary saved to {results_dir / 'phase7_ablation_report.md'}")


if __name__ == "__main__":
    main()
