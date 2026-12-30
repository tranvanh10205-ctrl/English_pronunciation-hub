"""Phase 4 End-to-End Training & Evaluation: Cross-Accent TS-TCC SSL + Hard Negatives + Rank-N-Contrast (RnC).

Runs:
  Step 4.2.1: Pronunciation-Preserving TS-TCC SSL + Completeness Hard Negatives (`stage2_w2v2_tstcc_ssl_v2`)
  Step 4.2.2: Rank-N-Contrast (RnC) + CCC-MSE + Synthetic Incomplete Fine-Tuning (`stage2_w2v2_tstcc_rnc_v2`)
              (+ optional Domain Adaptation on Vietnamese labeled calibration cache with SpeechOcean762 replay)
  Step 4.2.3: Quantitative Evaluation on Official Unseen Test Set (N=2,500, 125 speakers)
              + Synthetic Incomplete Completeness Separation Benchmark + Model Quality Gate verification.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

PROJECT_ROOT_BOOTSTRAP = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT_BOOTSTRAP) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT_BOOTSTRAP))

import numpy as np
import torch
from torch.utils.data import ConcatDataset, DataLoader

from pronunciation.data.dataset import SpeechFeatureDataset
from pronunciation.data.vietnamese_corpus import (
    SyntheticIncompleteFeatureDataset,
    assert_speaker_disjoint,
)
from pronunciation.evaluation import evaluate_checkpoint
from pronunciation.models import build_w2v2_fusion_from_configs
from pronunciation.training import load_pretrained_encoder, train_regression, train_self_supervised
from pronunciation.utils.config import load_project_configs
from pronunciation.utils.device import resolve_device
from pronunciation.utils.logging import setup_logger
from pronunciation.utils.seeding import set_seed
from scripts.verify_model_gate import evaluate_quality_gate


@torch.no_grad()
def evaluate_completeness_separation(
    model: torch.nn.Module,
    test_ds: SpeechFeatureDataset,
    device: torch.device,
    sample_count: int = 200,
    seed: int = 42,
) -> dict[str, float]:
    """Measure predicted completeness gap between full test utterances vs 40%-dropped incomplete copies."""
    model.eval()
    n = min(sample_count, len(test_ds))
    syn_ds = SyntheticIncompleteFeatureDataset(
        test_ds,
        incomplete_fraction=1.0,
        min_drop_frac=0.35,
        max_drop_frac=0.55,
        seed=seed,
    )
    full_scores: list[float] = []
    inc_scores: list[float] = []

    for idx in range(n):
        full_item = syn_ds[idx]
        inc_item = syn_ds[len(test_ds) + idx]

        for item, bucket in ((full_item, full_scores), (inc_item, inc_scores)):
            x = item["features"].unsqueeze(0).to(device)
            mask = item["valid_mask"].unsqueeze(0).to(device)
            avec = item["align_features"].unsqueeze(0).to(device)
            preds, _, _ = model(x, valid_mask=mask, align_features=avec)
            comp = float(max(0.0, min(10.0, preds[0, 2].item())))
            bucket.append(comp)

    mean_full = float(np.mean(full_scores))
    mean_inc = float(np.mean(inc_scores))
    return {
        "evaluated_pairs": n,
        "mean_pred_completeness_full": round(mean_full, 4),
        "mean_pred_completeness_incomplete": round(mean_inc, 4),
        "completeness_gap": round(mean_full - mean_inc, 4),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Phase 4 TS-TCC SSL v2 + Rank-N-Contrast fine-tuning.")
    parser.add_argument("--ssl-epochs", type=int, default=15, help="Epochs for Cross-Accent TS-TCC SSL pretraining.")
    parser.add_argument("--ft-epochs", type=int, default=35, help="Epochs for RnC + CCC-MSE fine-tuning.")
    parser.add_argument("--batch-size", type=int, default=32, help="Mini-batch size.")
    parser.add_argument("--rnc-weight", type=float, default=0.15, help="Weight gamma_RnC for Rank-N-Contrast loss.")
    parser.add_argument("--lambda-hn", type=float, default=0.35, help="Weight for Completeness Hard Negative SSL loss.")
    parser.add_argument("--incomplete-frac", type=float, default=0.25, help="Synthetic incomplete fraction added to train.")
    parser.add_argument("--vn-ssl-cache", type=Path, default=None, help="Optional cached Vietnamese unlabeled .pt for SSL.")
    parser.add_argument("--vn-train-cache", type=Path, default=None, help="Optional cached Vietnamese labeled .pt for Domain Adaptation.")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--skip-ssl", action="store_true", help="Reuse existing stage2_w2v2_tstcc_ssl_v2/ckp_best.pt.")
    parser.add_argument("--amp", action="store_true", help="Use mixed precision on CUDA.")
    args = parser.parse_args()

    project_root = Path(__file__).resolve().parents[1]
    cfg = load_project_configs(
        project_root / "configs",
        override_path=project_root / "configs" / "phase4_rnc_v2.yaml",
    )
    set_seed(args.seed, deterministic=True)
    device = resolve_device(str(cfg["training"]["device"]), require_cuda=False)

    processed_dir = project_root / cfg["dataset"]["processed_root"]
    train_ds = SpeechFeatureDataset(processed_dir / "train_features.pt")
    val_ds = SpeechFeatureDataset(processed_dir / "val_features.pt")
    test_ds = SpeechFeatureDataset(processed_dir / "test_features.pt")

    # Enforce strict speaker-disjointness before any training begins
    assert_speaker_disjoint(
        {
            "train": train_ds.speaker_ids,
            "val": val_ds.speaker_ids,
            "test": test_ds.speaker_ids,
        }
    )

    ssl_run_name = "stage2_w2v2_tstcc_ssl_v2"
    ft_run_name = "stage2_w2v2_tstcc_rnc_v2"
    ssl_dir = project_root / "experiments" / "checkpoints" / ssl_run_name
    ft_dir = project_root / "experiments" / "checkpoints" / ft_run_name
    logger = setup_logger("phase4_v2", log_file=project_root / "experiments" / "logs" / f"{ft_run_name}.log")
    pin_mem = device.type == "cuda"

    # ------------------------------------------------------------------
    # Step 4.2.1: Cross-Accent TS-TCC SSL + Hard Negatives
    # ------------------------------------------------------------------
    ssl_datasets: list[Any] = [train_ds]
    if args.vn_ssl_cache is not None and args.vn_ssl_cache.exists():
        vn_ssl_ds = SpeechFeatureDataset(args.vn_ssl_cache)
        assert_speaker_disjoint({"vn_ssl": vn_ssl_ds.speaker_ids, "test": test_ds.speaker_ids})
        ssl_datasets.append(vn_ssl_ds)
        logger.info(f"Merged Vietnamese SSL cache ({len(vn_ssl_ds)} utterances) into Cross-Accent SSL pool.")

    ssl_train_ds = ConcatDataset(ssl_datasets) if len(ssl_datasets) > 1 else train_ds
    ssl_train_loader = DataLoader(ssl_train_ds, batch_size=args.batch_size, shuffle=True, drop_last=True, pin_memory=pin_mem)
    ssl_val_loader = DataLoader(val_ds, batch_size=args.batch_size, shuffle=False, drop_last=False, pin_memory=pin_mem)

    ssl_model = build_w2v2_fusion_from_configs(cfg).to(device)
    pre_cfg = cfg["training"]["pretrain"]
    ssl_dir.mkdir(parents=True, exist_ok=True)
    (ssl_dir / "run_config.json").write_text(
        json.dumps({"mode": "self_supervised", "arch": "w2v2_fusion", "run_name": ssl_run_name, "configs": cfg}, indent=2),
        encoding="utf-8",
    )

    if args.skip_ssl and (ssl_dir / "ckp_best.pt").exists():
        ssl_summary = json.loads((ssl_dir / "summary.json").read_text(encoding="utf-8"))
        logger.info(f"Reusing completed SSL v2 checkpoint: {ssl_dir / 'ckp_best.pt'} (best_val_loss={ssl_summary['best_val_loss']})")
    else:
        logger.info(
            f"Starting Step 4.2.1 Cross-Accent TS-TCC SSL ({ssl_run_name}): "
            f"epochs={args.ssl_epochs}, lambda_hn={args.lambda_hn}, device={device}"
        )
        ssl_summary = train_self_supervised(
            model=ssl_model,
            train_loader=ssl_train_loader,
            val_loader=ssl_val_loader,
            aug_cfg=pre_cfg["augmentations"],
            device=device,
            run_dir=ssl_dir,
            plot_path=project_root / "experiments" / "plots" / f"{ssl_run_name}_loss.png",
            epochs=args.ssl_epochs,
            lr=float(pre_cfg["lr"]),
            weight_decay=float(pre_cfg["weight_decay"]),
            betas=tuple(float(b) for b in pre_cfg["betas"]),
            grad_clip_norm=float(cfg["training"].get("grad_clip_norm", 1.0)),
            use_amp=args.amp,
            seed=args.seed,
            use_pronunciation_preserving=True,
            lambda_hn=args.lambda_hn,
            logger=logger,
        )

    # ------------------------------------------------------------------
    # Step 4.2.2: Rank-N-Contrast (RnC) + CCC-MSE + Synthetic Incomplete
    # ------------------------------------------------------------------
    ft_train_ds = SyntheticIncompleteFeatureDataset(
        train_ds,
        incomplete_fraction=args.incomplete_frac,
        min_drop_frac=0.15,
        max_drop_frac=0.60,
        seed=args.seed,
    )
    ft_train_loader = DataLoader(ft_train_ds, batch_size=args.batch_size, shuffle=True, drop_last=False, pin_memory=pin_mem)
    ft_val_loader = DataLoader(val_ds, batch_size=args.batch_size, shuffle=False, drop_last=False, pin_memory=pin_mem)

    ft_model = build_w2v2_fusion_from_configs(cfg).to(device)
    load_info = load_pretrained_encoder(ft_model, ssl_dir / "ckp_best.pt", device=device)
    logger.info(f"Loaded SSL v2 encoder into {ft_run_name}: {load_info}")

    sup_cfg = cfg["training"]["supervised"]
    sched = sup_cfg["scheduler"]
    ft_dir.mkdir(parents=True, exist_ok=True)
    (ft_dir / "run_config.json").write_text(
        json.dumps(
            {
                "mode": "fine_tune",
                "arch": "w2v2_fusion",
                "run_name": ft_run_name,
                "pretrained_ckpt": str(ssl_dir / "ckp_best.pt"),
                "rnc_weight": args.rnc_weight,
                "lambda_hn": args.lambda_hn,
                "incomplete_fraction": args.incomplete_frac,
                "configs": cfg,
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    logger.info(
        f"Starting Step 4.2.2 RnC + CCC-MSE Fine-Tuning ({ft_run_name}): "
        f"epochs={args.ft_epochs}, rnc_weight={args.rnc_weight}, incomplete_frac={args.incomplete_frac}"
    )
    ft_summary = train_regression(
        model=ft_model,
        mode="fine_tune",
        train_loader=ft_train_loader,
        val_loader=ft_val_loader,
        device=device,
        run_dir=ft_dir,
        plot_path=project_root / "experiments" / "plots" / f"{ft_run_name}_loss.png",
        epochs=args.ft_epochs,
        lr=float(sup_cfg["lr"]),
        weight_decay=float(sup_cfg["weight_decay"]),
        betas=tuple(float(b) for b in sup_cfg["betas"]),
        loss_fn="ccc_mse_rnc",
        ccc_weight=float(sup_cfg.get("ccc_weight", 0.5)),
        rnc_weight=args.rnc_weight,
        rnc_temperature=float(sup_cfg.get("rnc_temperature", 2.0)),
        grad_clip_norm=float(cfg["training"].get("grad_clip_norm", 1.0)),
        early_stopping_patience=int(sup_cfg["early_stopping_patience"]),
        scheduler_factor=float(sched["factor"]),
        scheduler_patience=int(sched["patience"]),
        min_lr=float(sched["min_lr"]),
        use_amp=args.amp,
        logger=logger,
    )

    # Optional Stage 2 Domain Adaptation on Vietnamese Calibration Cache with SpeechOcean762 Replay
    if args.vn_train_cache is not None and args.vn_train_cache.exists():
        vn_tr = SpeechFeatureDataset(args.vn_train_cache)
        assert_speaker_disjoint({"vn_train": vn_tr.speaker_ids, "test": test_ds.speaker_ids})
        da_cfg = cfg["training"]["domain_adaptation"]
        replay_ds = ConcatDataset([vn_tr, train_ds])
        da_loader = DataLoader(replay_ds, batch_size=args.batch_size, shuffle=True, pin_memory=pin_mem)
        da_dir = project_root / "experiments" / "checkpoints" / f"{ft_run_name}_vn_da"
        ckpt_best = torch.load(ft_dir / "ckp_best.pt", map_location=device, weights_only=False)
        ft_model.load_state_dict(ckpt_best["model_state_dict"])
        train_regression(
            model=ft_model,
            mode="fine_tune",
            train_loader=da_loader,
            val_loader=ft_val_loader,
            device=device,
            run_dir=da_dir,
            epochs=int(da_cfg["epochs"]),
            lr=float(da_cfg["lr"]),
            encoder_lr_scale=float(da_cfg["encoder_lr_scale"]),
            loss_fn="ccc_mse_rnc",
            ccc_weight=0.5,
            rnc_weight=args.rnc_weight,
            use_amp=args.amp,
            logger=logger,
        )

    # ------------------------------------------------------------------
    # Step 4.2.3: Evaluation on Official Test Set + Completeness Separation + Model Gate
    # ------------------------------------------------------------------
    results_dir = project_root / "experiments" / "results"
    plots_dir = project_root / "experiments" / "plots"
    test_report = evaluate_checkpoint(
        cfg=cfg,
        checkpoint_path=ft_dir / "ckp_best.pt",
        dataset=test_ds,
        device=device,
        run_name=ft_run_name,
        results_dir=results_dir,
        plots_dir=plots_dir,
        save_csv=True,
        save_plots=True,
    )

    best_ckpt = torch.load(ft_dir / "ckp_best.pt", map_location=device, weights_only=False)
    ft_model.load_state_dict(best_ckpt["model_state_dict"])
    comp_sep = evaluate_completeness_separation(ft_model, test_ds, device=device, sample_count=200, seed=args.seed)

    # Compare v2.0 vs v1.0 baseline in a dedicated JSON report
    v1_path = results_dir / "stage2_comparison.json"
    v1_data = json.loads(v1_path.read_text(encoding="utf-8")) if v1_path.exists() else {}
    comparison = {
        "stage2_w2v2_tstcc_finetune": v1_data.get("stage2_w2v2_tstcc_finetune", {}),
        ft_run_name: test_report,
    }
    comp_json_path = results_dir / "phase4_v2_comparison.json"
    comp_json_path.write_text(json.dumps(comparison, indent=2), encoding="utf-8")

    sep_json_path = results_dir / "phase4_v2_completeness_separation.json"
    sep_json_path.write_text(json.dumps(comp_sep, indent=2), encoding="utf-8")

    gate_passed, gate_checks = evaluate_quality_gate(
        comparison_path=comp_json_path,
        run_name=ft_run_name,
        vn_report_path=sep_json_path,
        min_completeness_gap=2.0,
    )

    final_summary = {
        "ssl_run": ssl_run_name,
        "ssl_summary": ssl_summary,
        "ft_run": ft_run_name,
        "ft_summary": ft_summary,
        "completeness_separation": comp_sep,
        "model_quality_gate_passed": gate_passed,
        "model_quality_gate_checks": gate_checks,
    }
    (results_dir / "phase4_v2_summary.json").write_text(json.dumps(final_summary, indent=2), encoding="utf-8")
    logger.info(f"Phase 4 v2 Complete | Gate Passed={gate_passed} | Completeness Gap={comp_sep['completeness_gap']}")
    print(json.dumps(final_summary, indent=2))


if __name__ == "__main__":
    main()
