"""GPU smoke test for adapted TS-TCC on RTX 4050 using real cached SpeechOcean762 batches.

Tests:
1. CUDA availability (fails if unavailable; no silent CPU fallback).
2. SSL pretrain forward + backward + optimizer step (FP32 and AMP autocast).
3. Supervised 4-target regression forward + backward + optimizer step (FP32 and AMP).
4. Gradient finiteness and checkpoint save/load roundtrip.
5. Peak GPU VRAM and step timing reporting.
"""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

import torch

from pronunciation.data.augmentations import SpeechContrastiveAugmenter
from pronunciation.data.dataset import SpeechFeatureDataset
from pronunciation.models import MultiTargetRegressionLoss, build_model_from_configs
from pronunciation.utils.config import load_project_configs
from pronunciation.utils.device import get_device_info, resolve_device
from pronunciation.utils.seeding import set_seed


def _check_finite_grads(model: torch.nn.Module, require_params: list[str] | None = None) -> dict[str, int]:
    total_params = 0
    params_with_grad = 0
    for name, p in model.named_parameters():
        if not p.requires_grad:
            continue
        total_params += 1
        if p.grad is not None:
            if not torch.isfinite(p.grad).all():
                raise RuntimeError(f"Non-finite gradient detected in {name}")
            params_with_grad += 1
        elif require_params and any(name.startswith(prefix) for prefix in require_params):
            raise RuntimeError(f"Expected gradient for {name}, got None")
    return {"trainable_params": total_params, "params_with_grad": params_with_grad}


def run_smoke_test(batch_size: int = 16) -> dict[str, object]:
    project_root = Path(__file__).resolve().parent.parent
    cfg = load_project_configs(project_root / "configs")
    set_seed(int(cfg["training"]["seed"]), deterministic=True)
    device = resolve_device("cuda", require_cuda=True)

    train_cache = project_root / cfg["dataset"]["processed_root"] / "train_features.pt"
    ds = SpeechFeatureDataset(train_cache)
    n_take = min(batch_size, len(ds))
    batch_items = [ds[i] for i in range(n_take)]

    features = torch.stack([b["features"] for b in batch_items], dim=0).to(device)
    valid_mask = torch.stack([b["valid_mask"] for b in batch_items], dim=0).to(device)
    valid_lengths = torch.stack([b["valid_length"] for b in batch_items], dim=0)
    targets = torch.stack([b["targets"] for b in batch_items], dim=0).to(device)

    augmenter = SpeechContrastiveAugmenter(cfg["training"]["pretrain"]["augmentations"], seed=42)
    aug1_cpu, aug2_cpu = augmenter.augment_batch(
        torch.stack([b["features"] for b in batch_items], dim=0),
        valid_lengths=valid_lengths,
    )
    aug1 = aug1_cpu.to(device)
    aug2 = aug2_cpu.to(device)

    results: dict[str, object] = {
        "device_info": get_device_info(),
        "batch_size": n_take,
        "input_shape": list(features.shape),
    }

    # 1. FP32 SSL + Supervised Smoke Test
    torch.cuda.reset_peak_memory_stats(device)
    model = build_model_from_configs(cfg).to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=3e-4, weight_decay=3e-4)
    reg_criterion = MultiTargetRegressionLoss(
        loss_fn=cfg["training"]["supervised"]["loss_fn"],
        smooth_l1_beta=float(cfg["training"]["supervised"]["smooth_l1_beta"]),
    )

    model.train()
    optimizer.zero_grad()
    ssl_out = model.forward_pretrain(aug1, aug2, valid_mask=valid_mask)
    ssl_loss = ssl_out["loss"]
    assert torch.isfinite(ssl_loss), "FP32 SSL loss is non-finite"
    ssl_loss.backward()
    ssl_grad_stats = _check_finite_grads(model, require_params=["encoder", "temporal_contrasting"])
    optimizer.step()

    optimizer.zero_grad()
    preds, pooled, feat_seq = model(features, valid_mask=valid_mask)
    assert preds.shape == (n_take, 4)
    reg_loss, per_target = reg_criterion(preds, targets)
    assert torch.isfinite(reg_loss), "FP32 regression loss is non-finite"
    reg_loss.backward()
    sup_grad_stats = _check_finite_grads(model, require_params=["encoder", "pooling", "regression_head"])
    optimizer.step()

    fp32_peak_mb = round(torch.cuda.max_memory_allocated(device) / (1024**2), 2)
    results["fp32"] = {
        "feat_seq_shape": list(feat_seq.shape),
        "pooled_shape": list(pooled.shape),
        "preds_shape": list(preds.shape),
        "ssl_loss": round(float(ssl_loss.item()), 5),
        "tc_loss": round(float(ssl_out["tc_loss"].item()), 5),
        "cc_loss": round(float(ssl_out["cc_loss"].item()), 5),
        "reg_loss": round(float(reg_loss.item()), 5),
        "per_target_loss": {k: round(v, 5) for k, v in per_target.items()},
        "ssl_grad_stats": ssl_grad_stats,
        "sup_grad_stats": sup_grad_stats,
        "peak_vram_mb": fp32_peak_mb,
    }

    # 2. AMP (float16 autocast) SSL + Supervised Smoke Test
    torch.cuda.reset_peak_memory_stats(device)
    amp_model = build_model_from_configs(cfg).to(device)
    amp_opt = torch.optim.AdamW(amp_model.parameters(), lr=3e-4, weight_decay=3e-4)
    scaler = torch.amp.GradScaler("cuda")

    amp_opt.zero_grad()
    with torch.amp.autocast("cuda"):
        amp_ssl = amp_model.forward_pretrain(aug1, aug2, valid_mask=valid_mask)
    assert torch.isfinite(amp_ssl["loss"]), "AMP SSL loss is non-finite"
    scaler.scale(amp_ssl["loss"]).backward()
    scaler.unscale_(amp_opt)
    _check_finite_grads(amp_model, require_params=["encoder", "temporal_contrasting"])
    scaler.step(amp_opt)
    scaler.update()

    amp_opt.zero_grad()
    with torch.amp.autocast("cuda"):
        amp_preds, _, _ = amp_model(features, valid_mask=valid_mask)
        amp_reg, _ = reg_criterion(amp_preds, targets)
    assert torch.isfinite(amp_reg), "AMP regression loss is non-finite"
    scaler.scale(amp_reg).backward()
    scaler.unscale_(amp_opt)
    _check_finite_grads(amp_model, require_params=["encoder", "pooling", "regression_head"])
    scaler.step(amp_opt)
    scaler.update()

    amp_peak_mb = round(torch.cuda.max_memory_allocated(device) / (1024**2), 2)
    results["amp_fp16"] = {
        "ssl_loss": round(float(amp_ssl["loss"].item()), 5),
        "reg_loss": round(float(amp_reg.item()), 5),
        "peak_vram_mb": amp_peak_mb,
    }

    # 3. Checkpoint save & reload exact parity test
    amp_model.eval()
    with torch.no_grad():
        ref_preds, _, _ = amp_model(features, valid_mask=valid_mask)
    with tempfile.TemporaryDirectory() as tmpdir:
        ckpt_path = Path(tmpdir) / "smoke_ckpt.pt"
        torch.save({"model_state_dict": amp_model.state_dict()}, ckpt_path)
        reloaded = build_model_from_configs(cfg).to(device)
        state = torch.load(ckpt_path, map_location=device, weights_only=True)
        reloaded.load_state_dict(state["model_state_dict"])
        reloaded.eval()
        with torch.no_grad():
            new_preds, _, _ = reloaded(features, valid_mask=valid_mask)
        max_diff = float((ref_preds - new_preds).abs().max().item())
    assert max_diff < 1e-6, f"Checkpoint reload mismatch: {max_diff}"
    results["checkpoint_roundtrip_max_diff"] = max_diff

    out_path = project_root / "experiments" / "results" / "phase4_smoke_test.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(results, indent=2), encoding="utf-8")
    return results


if __name__ == "__main__":
    summary = run_smoke_test(batch_size=16)
    print(json.dumps(summary, indent=2))
