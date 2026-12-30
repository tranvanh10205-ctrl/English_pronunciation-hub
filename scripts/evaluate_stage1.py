"""Evaluate Stage 1 models on v2 official test set and compare against Phase 7 best."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from pronunciation.data.dataset import SpeechFeatureDataset
from pronunciation.evaluation import evaluate_checkpoint
from pronunciation.utils.config import load_project_configs
from pronunciation.utils.device import resolve_device


STAGE1_RUNS = [
    "stage1_supervised_bigru_cccmse",
    "stage1_tstcc_bigru_mse",
    "stage1_tstcc_bigru_cccmse",
]

COMPARE_RUNS = [
    "tstcc_finetune_mse",
    "cnn_bigru_baseline",
    "stage1_supervised_bigru_cccmse",
    "stage1_tstcc_bigru_mse",
    "stage1_tstcc_bigru_cccmse",
]


def main() -> None:
    project_root = Path(__file__).resolve().parent.parent
    cfg = load_project_configs(
        project_root / "configs",
        override_path=project_root / "configs" / "stage1_v2.yaml",
    )
    device = resolve_device(str(cfg["training"]["device"]), require_cuda=True)
    test_ds = SpeechFeatureDataset(project_root / cfg["dataset"]["processed_root"] / "test_features.pt")

    results_dir = project_root / "experiments" / "results"
    plots_dir = project_root / "experiments" / "plots"

    for run_name in STAGE1_RUNS:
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

    all_reports: dict[str, dict[str, Any]] = {}
    for name in COMPARE_RUNS:
        all_reports[name] = json.loads((results_dir / name / "test_evaluation.json").read_text(encoding="utf-8"))

    lines = [
        "# Stage 1 Improvement Evaluation vs Phase 7 Best (Official Test Set, N=2,500)",
        "",
        "## 1. Utterance-Level Comparison",
        "",
        "| Run | Macro MAE | Acc MAE / PCC / CCC | Flu MAE / PCC / CCC | Pro MAE / PCC / CCC | Comp MAE |",
        "| --- | ---: | --- | --- | --- | ---: |",
    ]
    for name in COMPARE_RUNS:
        ut = all_reports[name]["utterance_level"]
        pt = ut["per_target"]
        lines.append(
            f"| `{name}` | {ut['macro_avg']['mae']:.4f} | "
            f"{pt['accuracy']['mae']:.4f} / {pt['accuracy']['pearson_r']:.4f} / {pt['accuracy']['ccc']:.4f} | "
            f"{pt['fluency']['mae']:.4f} / {pt['fluency']['pearson_r']:.4f} / {pt['fluency']['ccc']:.4f} | "
            f"{pt['prosodic']['mae']:.4f} / {pt['prosodic']['pearson_r']:.4f} / {pt['prosodic']['ccc']:.4f} | "
            f"{pt['completeness']['mae']:.4f} |"
        )

    lines.extend(
        [
            "",
            "## 2. Prediction Spread (`pred_std` vs `true_std`) & Speaker-Level PCC (125 Speakers)",
            "",
            "| Run | Acc pred_std (true=1.538) | Flu pred_std (true=1.425) | Pro pred_std (true=1.433) | Spk Acc PCC | Spk Flu PCC | Spk Pro PCC |",
            "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
        ]
    )
    for name in COMPARE_RUNS:
        ut_pt = all_reports[name]["utterance_level"]["per_target"]
        sp_pt = all_reports[name]["speaker_level"]["per_target"]
        lines.append(
            f"| `{name}` | {ut_pt['accuracy']['pred_std']:.4f} | {ut_pt['fluency']['pred_std']:.4f} | "
            f"{ut_pt['prosodic']['pred_std']:.4f} | {sp_pt['accuracy']['pearson_r']:.4f} | "
            f"{sp_pt['fluency']['pearson_r']:.4f} | {sp_pt['prosodic']['pearson_r']:.4f} |"
        )

    out_md = results_dir / "stage1_comparison.md"
    out_md.write_text("\n".join(lines) + "\n", encoding="utf-8")
    (results_dir / "stage1_comparison.json").write_text(json.dumps(all_reports, indent=2), encoding="utf-8")
    print(out_md.read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
