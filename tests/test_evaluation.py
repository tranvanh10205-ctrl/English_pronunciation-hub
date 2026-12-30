"""Unit tests for Phase 6 independent per-target evaluation pipeline."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import torch

from pronunciation.data.dataset import SpeechFeatureDataset
from pronunciation.evaluation import (
    compute_completeness_diagnostics,
    compute_speaker_level_metrics,
    compute_total_metadata_correlations,
    evaluate_checkpoint,
)
from pronunciation.models import build_model_from_configs
from pronunciation.utils.config import load_project_configs


PROJECT_ROOT = Path(__file__).resolve().parent.parent


def test_completeness_diagnostics_and_speaker_aggregation() -> None:
    y_true = np.array(
        [
            [8.0, 8.0, 10.0, 8.0],
            [6.0, 7.0, 10.0, 6.0],
            [7.0, 7.0, 8.0, 7.0],
            [9.0, 9.0, 10.0, 9.0],
        ]
    )
    y_pred = np.array(
        [
            [8.1, 7.9, 9.9, 8.0],
            [6.2, 7.1, 9.9, 6.1],
            [7.0, 7.2, 9.8, 7.1],
            [8.8, 8.9, 10.0, 8.8],
        ]
    )
    diag = compute_completeness_diagnostics(y_true, y_pred)
    assert diag["completeness_eq_10"]["count"] == 3
    assert diag["completeness_lt_10"]["count"] == 1

    spk_res = compute_speaker_level_metrics(["s1", "s1", "s2", "s2"], y_true, y_pred)
    assert spk_res["num_speakers"] == 2
    assert spk_res["per_target"]["accuracy"]["mae"] >= 0.0

    totals = np.array([8.0, 6.0, 7.0, 9.0])
    corr = compute_total_metadata_correlations(y_true, y_pred, totals)
    assert corr["true_vs_total_pcc"]["accuracy"] == 1.0
    assert corr["pred_mean4_vs_total_pcc"] is not None


def test_evaluate_checkpoint_generates_csv_json_and_plots(tmp_path: Path) -> None:
    assert torch.cuda.is_available()
    device = torch.device("cuda")
    cfg = load_project_configs(PROJECT_ROOT / "configs")
    model = build_model_from_configs(cfg).to(device)

    ckpt_path = tmp_path / "ckp_best.pt"
    torch.save({"epoch": 3, "model_state_dict": model.state_dict()}, ckpt_path)

    cache_path = tmp_path / "test.pt"
    torch.save(
        {
            "features": torch.randn(6, 80, 800),
            "valid_lengths": torch.full((6,), 300, dtype=torch.int32),
            "targets": torch.tensor(
                [
                    [8, 8, 10, 8],
                    [7, 7, 10, 7],
                    [6, 7, 8, 6],
                    [9, 9, 10, 9],
                    [5, 6, 10, 5],
                    [8, 7, 10, 8],
                ],
                dtype=torch.float32,
            ),
            "totals": torch.tensor([8, 7, 6, 9, 5, 8], dtype=torch.float32),
            "utt_ids": [f"u{i}" for i in range(6)],
            "speaker_ids": ["s1", "s1", "s2", "s2", "s3", "s3"],
        },
        cache_path,
    )
    ds = SpeechFeatureDataset(cache_path)
    res_dir = tmp_path / "results"
    plot_dir = tmp_path / "plots"

    rep = evaluate_checkpoint(
        cfg=cfg,
        checkpoint_path=ckpt_path,
        dataset=ds,
        device=device,
        run_name="unit_eval",
        results_dir=res_dir,
        plots_dir=plot_dir,
        save_csv=True,
        save_plots=True,
    )
    assert rep["num_utterances"] == 6
    csv_file = res_dir / "unit_eval" / "test_predictions.csv"
    assert csv_file.exists()
    df = pd.read_csv(csv_file)
    assert len(df) == 6
    assert "total_metadata" in df.columns
    assert (res_dir / "unit_eval" / "test_evaluation.json").exists()
    assert len(rep["plots"]) == 3
    for p in rep["plots"]:
        assert Path(p).exists()
