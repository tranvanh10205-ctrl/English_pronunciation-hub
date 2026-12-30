"""Training loops for TS-TCC pretraining and 4-target regression modes.

Never loads or evaluates the ``test`` partition during training or model selection.
"""

from __future__ import annotations

import json
import time
from contextlib import nullcontext
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import torch
from torch.utils.data import DataLoader

from pronunciation.data.augmentations import (
    PronunciationPreservingAugmenter,
    SpeechContrastiveAugmenter,
)
from pronunciation.evaluation.metrics import PRIMARY_TARGETS, compute_regression_metrics
from pronunciation.models import MultiTargetRegressionLoss, PronunciationTSTCC


def _save_loss_plot(history: list[dict[str, Any]], out_path: Path, title: str) -> None:
    epochs = [h["epoch"] for h in history]
    train_losses = [h["train_loss"] for h in history]
    val_losses = [h["val_loss"] for h in history]

    fig, ax = plt.subplots(figsize=(7.5, 4.2))
    ax.plot(epochs, train_losses, label="train_loss", marker="o", markersize=3)
    ax.plot(epochs, val_losses, label="val_loss", marker="s", markersize=3)
    ax.set_xlabel("Epoch")
    ax.set_ylabel("Loss")
    ax.set_title(title)
    ax.grid(True, alpha=0.3)
    ax.legend()
    fig.tight_layout()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=150)
    plt.close(fig)


def load_pretrained_encoder(
    model: PronunciationTSTCC,
    checkpoint_path: str | Path,
    device: torch.device,
) -> dict[str, int]:
    """Load encoder weights from a self-supervised TS-TCC checkpoint."""
    ckpt = torch.load(Path(checkpoint_path), map_location=device, weights_only=False)
    state_dict = ckpt["model_state_dict"] if "model_state_dict" in ckpt else ckpt
    encoder_weights = {k: v for k, v in state_dict.items() if k.startswith("encoder.")}
    if not encoder_weights:
        raise ValueError(f"No 'encoder.*' parameters found in {checkpoint_path}")
    missing, unexpected = model.load_state_dict(encoder_weights, strict=False)
    return {
        "loaded_encoder_keys": len(encoder_weights),
        "missing_non_encoder_keys": len(missing),
        "unexpected_keys": len(unexpected),
    }


def _step_optimizer_with_accum(
    loss: torch.Tensor,
    model: torch.nn.Module,
    optimizer: torch.optim.Optimizer,
    scaler: torch.amp.GradScaler | None,
    grad_clip_norm: float,
    step_idx: int,
    total_batches: int,
    accum_steps: int,
) -> None:
    scaled_loss = loss / accum_steps
    if scaler is not None:
        scaler.scale(scaled_loss).backward()
    else:
        scaled_loss.backward()

    is_step = ((step_idx + 1) % accum_steps == 0) or (step_idx + 1 == total_batches)
    if not is_step:
        return

    if scaler is not None:
        if grad_clip_norm > 0:
            scaler.unscale_(optimizer)
            torch.nn.utils.clip_grad_norm_(model.parameters(), grad_clip_norm)
        scaler.step(optimizer)
        scaler.update()
    else:
        if grad_clip_norm > 0:
            torch.nn.utils.clip_grad_norm_(model.parameters(), grad_clip_norm)
        optimizer.step()
    optimizer.zero_grad(set_to_none=True)


def train_self_supervised(
    model: PronunciationTSTCC,
    train_loader: DataLoader,
    val_loader: DataLoader,
    aug_cfg: dict[str, Any],
    device: torch.device,
    run_dir: Path,
    plot_path: Path | None = None,
    epochs: int = 30,
    lr: float = 3e-4,
    weight_decay: float = 3e-4,
    betas: tuple[float, float] = (0.9, 0.99),
    grad_accum_steps: int = 1,
    grad_clip_norm: float = 1.0,
    use_amp: bool = False,
    seed: int = 42,
    use_pronunciation_preserving: bool = False,
    lambda_hn: float = 0.0,
    logger: Any = None,
) -> dict[str, Any]:
    """Run TS-TCC self-supervised pretraining on train and validate on val."""
    run_dir.mkdir(parents=True, exist_ok=True)
    optimizer = torch.optim.AdamW(model.parameters(), lr=lr, betas=betas, weight_decay=weight_decay)
    scaler = torch.amp.GradScaler("cuda") if (use_amp and device.type == "cuda") else None
    amp_ctx = (lambda: torch.amp.autocast("cuda")) if (use_amp and device.type == "cuda") else nullcontext

    aug_cls = PronunciationPreservingAugmenter if (use_pronunciation_preserving or lambda_hn > 0.0) else SpeechContrastiveAugmenter
    train_aug = aug_cls(aug_cfg, seed=seed)
    val_aug_seed = seed + 999

    best_val_loss = float("inf")
    best_epoch = 0
    history: list[dict[str, Any]] = []
    start_t = time.perf_counter()
    if device.type == "cuda":
        torch.cuda.reset_peak_memory_stats(device)

    for epoch in range(1, epochs + 1):
        model.train()
        optimizer.zero_grad(set_to_none=True)
        tr_losses, tr_tc, tr_cc, tr_hn = [], [], [], []

        total_batches = len(train_loader)
        for step_idx, batch in enumerate(train_loader):
            feats_cpu = batch["features"]
            vlens_cpu = batch["valid_length"]
            aug1_cpu, aug2_cpu = train_aug.augment_batch(feats_cpu, valid_lengths=vlens_cpu)

            aug1 = aug1_cpu.to(device, non_blocking=True)
            aug2 = aug2_cpu.to(device, non_blocking=True)
            valid_mask = batch["valid_mask"].to(device, non_blocking=True)

            hard_neg = None
            hard_neg_mask = None
            if lambda_hn > 0.0 and isinstance(train_aug, PronunciationPreservingAugmenter):
                hn_cpu, hn_mask_cpu, _ = train_aug.make_completeness_hard_negative(feats_cpu, vlens_cpu)
                hard_neg = hn_cpu.to(device, non_blocking=True)
                hard_neg_mask = hn_mask_cpu.to(device, non_blocking=True)

            with amp_ctx():
                if hard_neg is not None:
                    out = model.forward_pretrain(
                        aug1,
                        aug2,
                        valid_mask=valid_mask,
                        hard_neg=hard_neg,
                        hard_neg_mask=hard_neg_mask,
                        lambda_hn=lambda_hn,
                    )
                else:
                    out = model.forward_pretrain(aug1, aug2, valid_mask=valid_mask)
                loss = out["loss"]

            _step_optimizer_with_accum(
                loss=loss,
                model=model,
                optimizer=optimizer,
                scaler=scaler,
                grad_clip_norm=grad_clip_norm,
                step_idx=step_idx,
                total_batches=total_batches,
                accum_steps=grad_accum_steps,
            )
            tr_losses.append(float(loss.item()))
            tr_tc.append(float(out["tc_loss"].item()))
            tr_cc.append(float(out["cc_loss"].item()))
            tr_hn.append(float(out["hn_loss"].item()) if "hn_loss" in out else 0.0)

        # Deterministic validation SSL loss
        model.eval()
        val_aug = aug_cls(aug_cfg, seed=val_aug_seed)
        val_losses, val_tc, val_cc, val_hn = [], [], [], []
        with torch.no_grad():
            for batch in val_loader:
                feats_cpu = batch["features"]
                vlens_cpu = batch["valid_length"]
                aug1_cpu, aug2_cpu = val_aug.augment_batch(feats_cpu, valid_lengths=vlens_cpu)
                aug1 = aug1_cpu.to(device, non_blocking=True)
                aug2 = aug2_cpu.to(device, non_blocking=True)
                valid_mask = batch["valid_mask"].to(device, non_blocking=True)
                hard_neg = None
                hard_neg_mask = None
                if lambda_hn > 0.0 and isinstance(val_aug, PronunciationPreservingAugmenter):
                    hn_cpu, hn_mask_cpu, _ = val_aug.make_completeness_hard_negative(feats_cpu, vlens_cpu)
                    hard_neg = hn_cpu.to(device, non_blocking=True)
                    hard_neg_mask = hn_mask_cpu.to(device, non_blocking=True)
                with amp_ctx():
                    if hard_neg is not None:
                        out = model.forward_pretrain(
                            aug1,
                            aug2,
                            valid_mask=valid_mask,
                            hard_neg=hard_neg,
                            hard_neg_mask=hard_neg_mask,
                            lambda_hn=lambda_hn,
                        )
                    else:
                        out = model.forward_pretrain(aug1, aug2, valid_mask=valid_mask)
                val_losses.append(float(out["loss"].item()))
                val_tc.append(float(out["tc_loss"].item()))
                val_cc.append(float(out["cc_loss"].item()))
                val_hn.append(float(out["hn_loss"].item()) if "hn_loss" in out else 0.0)

        mean_tr = float(np.mean(tr_losses))
        mean_val = float(np.mean(val_losses))
        rec = {
            "epoch": epoch,
            "train_loss": round(mean_tr, 6),
            "train_tc_loss": round(float(np.mean(tr_tc)), 6),
            "train_cc_loss": round(float(np.mean(tr_cc)), 6),
            "train_hn_loss": round(float(np.mean(tr_hn)), 6),
            "val_loss": round(mean_val, 6),
            "val_tc_loss": round(float(np.mean(val_tc)), 6),
            "val_cc_loss": round(float(np.mean(val_cc)), 6),
            "val_hn_loss": round(float(np.mean(val_hn)), 6),
        }
        history.append(rec)

        if mean_val < best_val_loss:
            best_val_loss = mean_val
            best_epoch = epoch
            torch.save(
                {"epoch": epoch, "val_loss": mean_val, "model_state_dict": model.state_dict()},
                run_dir / "ckp_best.pt",
            )

        if logger is not None and (epoch == 1 or epoch % 5 == 0 or epoch == epochs):
            logger.info(
                f"[SSL] Epoch {epoch:02d}/{epochs:02d} | train_loss={mean_tr:.4f} (tc={rec['train_tc_loss']:.4f}, cc={rec['train_cc_loss']:.4f}) | val_loss={mean_val:.4f}"
            )

    torch.save(
        {"epoch": epochs, "val_loss": history[-1]["val_loss"], "model_state_dict": model.state_dict()},
        run_dir / "ckp_last.pt",
    )
    (run_dir / "history.json").write_text(json.dumps(history, indent=2), encoding="utf-8")
    if plot_path is not None:
        _save_loss_plot(history, plot_path, "TS-TCC Self-Supervised Pretraining Loss")

    peak_vram_mb = round(torch.cuda.max_memory_allocated(device) / (1024**2), 2) if device.type == "cuda" else 0.0
    summary = {
        "mode": "self_supervised",
        "epochs_completed": epochs,
        "best_epoch": best_epoch,
        "best_val_loss": round(best_val_loss, 6),
        "final_train_loss": history[-1]["train_loss"],
        "final_val_loss": history[-1]["val_loss"],
        "peak_vram_mb": peak_vram_mb,
        "elapsed_sec": round(time.perf_counter() - start_t, 2),
        "best_checkpoint": str(run_dir / "ckp_best.pt"),
    }
    (run_dir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


def train_regression(
    model: PronunciationTSTCC,
    mode: str,
    train_loader: DataLoader,
    val_loader: DataLoader,
    device: torch.device,
    run_dir: Path,
    plot_path: Path | None = None,
    epochs: int = 40,
    lr: float = 3e-4,
    weight_decay: float = 3e-4,
    betas: tuple[float, float] = (0.9, 0.99),
    loss_fn: str = "smooth_l1",
    smooth_l1_beta: float = 0.5,
    ccc_weight: float = 0.5,
    rnc_weight: float = 0.0,
    rnc_temperature: float = 2.0,
    encoder_lr_scale: float = 1.0,
    grad_accum_steps: int = 1,
    grad_clip_norm: float = 1.0,
    early_stopping_patience: int = 10,
    scheduler_factor: float = 0.5,
    scheduler_patience: int = 4,
    min_lr: float = 1e-6,
    use_amp: bool = False,
    logger: Any = None,
) -> dict[str, Any]:
    """Train 4-target pronunciation regression in supervised, fine_tune, or linear_probe mode."""
    run_dir.mkdir(parents=True, exist_ok=True)
    freeze_encoder = mode in ("linear_probe", "random_init")
    if freeze_encoder:
        model.set_encoder_trainable(False)
    else:
        model.set_encoder_trainable(True)

    if not freeze_encoder and encoder_lr_scale != 1.0 and hasattr(model, "encoder"):
        enc_params = [p for n, p in model.named_parameters() if p.requires_grad and n.startswith("encoder.")]
        head_params = [p for n, p in model.named_parameters() if p.requires_grad and not n.startswith("encoder.")]
        param_groups = [
            {"params": enc_params, "lr": lr * float(encoder_lr_scale)},
            {"params": head_params, "lr": lr},
        ]
        optimizer = torch.optim.AdamW(param_groups, lr=lr, betas=betas, weight_decay=weight_decay)
    else:
        trainable_params = [p for p in model.parameters() if p.requires_grad]
        optimizer = torch.optim.AdamW(trainable_params, lr=lr, betas=betas, weight_decay=weight_decay)

    scheduler = torch.optim.lr_scheduler.ReduceLROnPlateau(
        optimizer, mode="min", factor=scheduler_factor, patience=scheduler_patience, min_lr=min_lr
    )
    criterion = MultiTargetRegressionLoss(
        loss_fn=loss_fn,
        smooth_l1_beta=smooth_l1_beta,
        ccc_weight=ccc_weight,
        rnc_weight=rnc_weight,
        rnc_temperature=rnc_temperature,
    )
    scaler = torch.amp.GradScaler("cuda") if (use_amp and device.type == "cuda") else None
    amp_ctx = (lambda: torch.amp.autocast("cuda")) if (use_amp and device.type == "cuda") else nullcontext

    best_val_loss = float("inf")
    best_epoch = 0
    best_val_metrics: dict[str, Any] = {}
    epochs_without_improve = 0
    history: list[dict[str, Any]] = []
    start_t = time.perf_counter()
    if device.type == "cuda":
        torch.cuda.reset_peak_memory_stats(device)

    for epoch in range(1, epochs + 1):
        model.train()
        if freeze_encoder:
            # Keep BatchNorm running stats frozen when encoder is frozen
            model.encoder.eval()
        optimizer.zero_grad(set_to_none=True)
        tr_losses = []
        total_batches = len(train_loader)

        for step_idx, batch in enumerate(train_loader):
            feats = batch["features"].to(device, non_blocking=True)
            valid_mask = batch["valid_mask"].to(device, non_blocking=True)
            targets = batch["targets"].to(device, non_blocking=True)
            align_feats = (
                batch["align_features"].to(device, non_blocking=True)
                if ("align_features" in batch and getattr(model, "supports_align_features", False))
                else None
            )

            with amp_ctx():
                if align_feats is not None:
                    preds, emb, _ = model(feats, valid_mask=valid_mask, align_features=align_feats)
                else:
                    preds, emb, _ = model(feats, valid_mask=valid_mask)
                loss, _ = criterion(preds, targets, embeddings=emb)

            _step_optimizer_with_accum(
                loss=loss,
                model=model,
                optimizer=optimizer,
                scaler=scaler,
                grad_clip_norm=grad_clip_norm,
                step_idx=step_idx,
                total_batches=total_batches,
                accum_steps=grad_accum_steps,
            )
            tr_losses.append(float(loss.item()))

        model.eval()
        val_losses = []
        all_true, all_pred = [], []
        with torch.no_grad():
            for batch in val_loader:
                feats = batch["features"].to(device, non_blocking=True)
                valid_mask = batch["valid_mask"].to(device, non_blocking=True)
                targets = batch["targets"].to(device, non_blocking=True)
                align_feats = (
                    batch["align_features"].to(device, non_blocking=True)
                    if ("align_features" in batch and getattr(model, "supports_align_features", False))
                    else None
                )
                with amp_ctx():
                    if align_feats is not None:
                        preds, emb, _ = model(feats, valid_mask=valid_mask, align_features=align_feats)
                    else:
                        preds, emb, _ = model(feats, valid_mask=valid_mask)
                    loss, _ = criterion(preds, targets, embeddings=emb)
                val_losses.append(float(loss.item()))
                all_true.append(targets.detach().cpu().numpy())
                all_pred.append(preds.detach().float().cpu().numpy())

        mean_tr = float(np.mean(tr_losses))
        mean_val = float(np.mean(val_losses))
        y_true_np = np.concatenate(all_true, axis=0)
        y_pred_np = np.concatenate(all_pred, axis=0)
        val_metrics = compute_regression_metrics(y_true_np, y_pred_np, PRIMARY_TARGETS)
        scheduler.step(mean_val)

        cur_lr = float(optimizer.param_groups[0]["lr"])
        rec = {
            "epoch": epoch,
            "lr": cur_lr,
            "train_loss": round(mean_tr, 6),
            "val_loss": round(mean_val, 6),
            "val_macro_mae": val_metrics["macro_avg"]["mae"],
            "val_macro_pcc": val_metrics["macro_avg"]["pearson_r_valid_mean"],
            "val_per_target": {
                t: {
                    "mae": val_metrics["per_target"][t]["mae"],
                    "pearson_r": val_metrics["per_target"][t]["pearson_r"],
                }
                for t in PRIMARY_TARGETS
            },
        }
        history.append(rec)

        if mean_val < best_val_loss:
            best_val_loss = mean_val
            best_epoch = epoch
            best_val_metrics = val_metrics
            epochs_without_improve = 0
            torch.save(
                {
                    "epoch": epoch,
                    "mode": mode,
                    "val_loss": mean_val,
                    "val_metrics": val_metrics,
                    "model_state_dict": model.state_dict(),
                },
                run_dir / "ckp_best.pt",
            )
        else:
            epochs_without_improve += 1

        if logger is not None and (epoch == 1 or epoch % 5 == 0 or epoch == epochs or epochs_without_improve == 0):
            logger.info(
                f"[{mode}] Ep {epoch:02d}/{epochs:02d} lr={cur_lr:.2e} | tr={mean_tr:.4f} val={mean_val:.4f} | macro_mae={rec['val_macro_mae']:.4f} pcc={rec['val_macro_pcc']}"
            )

        if early_stopping_patience > 0 and epochs_without_improve >= early_stopping_patience:
            if logger is not None:
                logger.info(f"[{mode}] Early stopping triggered at epoch {epoch} (best epoch={best_epoch})")
            break

    torch.save(
        {"epoch": history[-1]["epoch"], "mode": mode, "val_loss": history[-1]["val_loss"], "model_state_dict": model.state_dict()},
        run_dir / "ckp_last.pt",
    )
    (run_dir / "history.json").write_text(json.dumps(history, indent=2), encoding="utf-8")
    if plot_path is not None:
        _save_loss_plot(history, plot_path, f"{mode} Training vs Validation Loss")

    peak_vram_mb = round(torch.cuda.max_memory_allocated(device) / (1024**2), 2) if device.type == "cuda" else 0.0
    summary = {
        "mode": mode,
        "trainable_param_count": sum(p.numel() for p in model.parameters() if p.requires_grad),
        "total_param_count": sum(p.numel() for p in model.parameters()),
        "epochs_completed": len(history),
        "best_epoch": best_epoch,
        "best_val_loss": round(best_val_loss, 6),
        "best_val_metrics": best_val_metrics,
        "peak_vram_mb": peak_vram_mb,
        "elapsed_sec": round(time.perf_counter() - start_t, 2),
        "best_checkpoint": str(run_dir / "ckp_best.pt"),
    }
    (run_dir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary
