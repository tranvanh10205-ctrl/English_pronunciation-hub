"""Train supervised baseline or TS-TCC models (SSL, fine_tune, linear_probe).

Strictly trains on ``train`` and validates on ``val``; never accesses ``test``.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from torch.utils.data import DataLoader

from pronunciation.data.dataset import SpeechFeatureDataset
from pronunciation.models import (
    build_cnn_bigru_from_configs,
    build_model_from_configs,
    build_w2v2_fusion_from_configs,
)
from pronunciation.training import load_pretrained_encoder, train_regression, train_self_supervised
from pronunciation.utils.config import load_project_configs
from pronunciation.utils.device import resolve_device
from pronunciation.utils.logging import setup_logger
from pronunciation.utils.seeding import set_seed


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Train SpeechOcean762 + TS-TCC models.")
    parser.add_argument(
        "--mode",
        required=True,
        choices=("supervised", "self_supervised", "fine_tune", "linear_probe", "random_init"),
        help="Training mode.",
    )
    parser.add_argument("--arch", default="ts_tcc", choices=("ts_tcc", "cnn_bigru", "w2v2_fusion"), help="Model architecture.")
    parser.add_argument("--run-name", required=True, help="Directory name under experiments/checkpoints/.")
    parser.add_argument("--override-config", default=None, help="Optional YAML override (e.g. configs/stage1_v2.yaml).")
    parser.add_argument("--pretrained-ckpt", default=None, help="Path to SSL ckp_best.pt for fine_tune/linear_probe.")
    parser.add_argument("--epochs", type=int, default=None, help="Override epoch count from configs/training.yaml.")
    parser.add_argument("--batch-size", type=int, default=None, help="Override batch size.")
    parser.add_argument("--lr", type=float, default=None, help="Override learning rate.")
    parser.add_argument("--loss-fn", default=None, choices=("smooth_l1", "mse", "l1", "ccc_mse"), help="Override regression loss.")
    parser.add_argument("--ccc-weight", type=float, default=None, help="CCC penalty weight for loss_fn=ccc_mse.")
    parser.add_argument("--use-bigru-head", action="store_true", help="Enable residual BiGRU sequence layer in TS-TCC head.")
    parser.add_argument("--lambda-tc", type=float, default=None, help="Override TS-TCC temporal contrasting weight.")
    parser.add_argument("--lambda-cc", type=float, default=None, help="Override TS-TCC contextual contrasting weight.")
    parser.add_argument("--seed", type=int, default=None, help="Override random seed.")
    parser.add_argument("--amp", action="store_true", help="Enable mixed precision autocast on CUDA.")
    parser.add_argument("--num-workers", type=int, default=0, help="DataLoader worker count (0 optimal for RAM caches).")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    project_root = Path(__file__).resolve().parent.parent
    cfg = load_project_configs(project_root / "configs", override_path=args.override_config)
    if args.use_bigru_head:
        cfg["model"]["regression_head"]["use_bigru_head"] = True
    tr_cfg = cfg["training"]
    ds_cfg = cfg["dataset"]

    seed = int(args.seed if args.seed is not None else tr_cfg["seed"])
    set_seed(seed, deterministic=bool(tr_cfg.get("deterministic", True)))
    device = resolve_device(str(tr_cfg["device"]), require_cuda=bool(tr_cfg.get("require_cuda", True)))

    run_dir = project_root / "experiments" / "checkpoints" / args.run_name
    run_dir.mkdir(parents=True, exist_ok=True)
    log_path = project_root / "experiments" / "logs" / f"{args.run_name}.log"
    plot_path = project_root / "experiments" / "plots" / f"{args.run_name}_loss.png"
    logger = setup_logger(f"train.{args.run_name}", log_file=log_path)

    processed_dir = project_root / ds_cfg["processed_root"]
    train_ds = SpeechFeatureDataset(processed_dir / "train_features.pt")
    val_ds = SpeechFeatureDataset(processed_dir / "val_features.pt")

    batch_size = int(args.batch_size if args.batch_size is not None else tr_cfg["batch_size"])
    pin_mem = bool(tr_cfg.get("pin_memory", True)) and device.type == "cuda"

    train_loader = DataLoader(
        train_ds,
        batch_size=batch_size,
        shuffle=True,
        drop_last=(args.mode == "self_supervised"),
        num_workers=args.num_workers,
        pin_memory=pin_mem,
    )
    val_loader = DataLoader(
        val_ds,
        batch_size=batch_size,
        shuffle=False,
        drop_last=False,
        num_workers=args.num_workers,
        pin_memory=pin_mem,
    )

    if args.lambda_tc is not None:
        cfg["model"]["loss_weights"]["lambda_tc"] = float(args.lambda_tc)
    if args.lambda_cc is not None:
        cfg["model"]["loss_weights"]["lambda_cc"] = float(args.lambda_cc)

    if args.arch == "cnn_bigru":
        if args.mode != "supervised":
            raise ValueError("cnn_bigru architecture only supports --mode supervised")
        model = build_cnn_bigru_from_configs(cfg).to(device)
    elif args.arch == "w2v2_fusion":
        model = build_w2v2_fusion_from_configs(cfg).to(device)
    else:
        model = build_model_from_configs(cfg).to(device)

    if args.mode in ("fine_tune", "linear_probe"):
        if not args.pretrained_ckpt:
            raise ValueError(f"--pretrained-ckpt is required for mode={args.mode}")
        load_info = load_pretrained_encoder(model, args.pretrained_ckpt, device=device)
        logger.info(f"Loaded pretrained encoder from {args.pretrained_ckpt}: {load_info}")

    use_amp = bool(args.amp or tr_cfg.get("use_amp", False))
    accum_steps = int(tr_cfg.get("grad_accum_steps", 1))
    grad_clip = float(tr_cfg.get("grad_clip_norm", 1.0))

    (run_dir / "run_config.json").write_text(
        json.dumps(
            {
                "mode": args.mode,
                "arch": args.arch,
                "run_name": args.run_name,
                "seed": seed,
                "batch_size": batch_size,
                "grad_accum_steps": accum_steps,
                "use_amp": use_amp,
                "pretrained_ckpt": args.pretrained_ckpt,
                "configs": cfg,
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    if args.mode == "self_supervised":
        pre_cfg = tr_cfg["pretrain"]
        epochs = int(args.epochs if args.epochs is not None else pre_cfg["epochs"])
        lr = float(args.lr if args.lr is not None else pre_cfg["lr"])
        summary = train_self_supervised(
            model=model,
            train_loader=train_loader,
            val_loader=val_loader,
            aug_cfg=pre_cfg["augmentations"],
            device=device,
            run_dir=run_dir,
            plot_path=plot_path,
            epochs=epochs,
            lr=lr,
            weight_decay=float(pre_cfg["weight_decay"]),
            betas=tuple(float(b) for b in pre_cfg["betas"]),
            grad_accum_steps=accum_steps,
            grad_clip_norm=grad_clip,
            use_amp=use_amp,
            seed=seed,
            logger=logger,
        )
    else:
        sup_cfg = tr_cfg["supervised"]
        epochs = int(args.epochs if args.epochs is not None else sup_cfg["epochs"])
        lr = float(args.lr if args.lr is not None else sup_cfg["lr"])
        loss_fn = str(args.loss_fn if args.loss_fn is not None else sup_cfg["loss_fn"])
        ccc_weight = float(args.ccc_weight if args.ccc_weight is not None else sup_cfg.get("ccc_weight", 0.5))
        sched = sup_cfg["scheduler"]
        summary = train_regression(
            model=model,
            mode=args.mode,
            train_loader=train_loader,
            val_loader=val_loader,
            device=device,
            run_dir=run_dir,
            plot_path=plot_path,
            epochs=epochs,
            lr=lr,
            weight_decay=float(sup_cfg["weight_decay"]),
            betas=tuple(float(b) for b in sup_cfg["betas"]),
            loss_fn=loss_fn,
            smooth_l1_beta=float(sup_cfg["smooth_l1_beta"]),
            ccc_weight=ccc_weight,
            grad_accum_steps=accum_steps,
            grad_clip_norm=grad_clip,
            early_stopping_patience=int(sup_cfg["early_stopping_patience"]),
            scheduler_factor=float(sched["factor"]),
            scheduler_patience=int(sched["patience"]),
            min_lr=float(sched["min_lr"]),
            use_amp=use_amp,
            logger=logger,
        )

    logger.info(f"Run '{args.run_name}' finished. Summary: {json.dumps(summary)}")


if __name__ == "__main__":
    main()
