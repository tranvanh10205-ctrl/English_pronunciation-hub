"""Contrastive (NT-Xent, Rank-N-Contrast, Hard-Negative) and multi-output regression losses."""

from __future__ import annotations

import torch
import torch.nn.functional as F
from torch import nn


class NTXentLoss(nn.Module):
    """Dynamic-batch Normalized Temperature-Scaled Cross-Entropy loss (AMP-safe)."""

    def __init__(self, temperature: float = 0.2, use_cosine_similarity: bool = True) -> None:
        super().__init__()
        self.temperature = float(temperature)
        self.use_cosine_similarity = bool(use_cosine_similarity)
        self.criterion = nn.CrossEntropyLoss(reduction="sum")

    @staticmethod
    def _correlated_mask(batch_size: int, device: torch.device) -> torch.Tensor:
        eye = torch.eye(2 * batch_size, device=device, dtype=torch.bool)
        pos_upper = torch.diag(torch.ones(batch_size, device=device, dtype=torch.bool), diagonal=batch_size)
        pos_lower = torch.diag(torch.ones(batch_size, device=device, dtype=torch.bool), diagonal=-batch_size)
        return ~(eye | pos_upper | pos_lower)

    def forward(self, zis: torch.Tensor, zjs: torch.Tensor) -> torch.Tensor:
        if zis.shape != zjs.shape:
            raise ValueError(f"Mismatched projection shapes: {tuple(zis.shape)} vs {tuple(zjs.shape)}")
        batch_size = zis.shape[0]
        if batch_size < 2:
            return zis.new_zeros((), dtype=torch.float32)

        reps = torch.cat([zjs.float(), zis.float()], dim=0)  # (2B, D)
        if self.use_cosine_similarity:
            reps = F.normalize(reps, dim=-1)
        sim_matrix = torch.matmul(reps, reps.transpose(0, 1))  # (2B, 2B)

        l_pos = torch.diag(sim_matrix, batch_size)
        r_pos = torch.diag(sim_matrix, -batch_size)
        positives = torch.cat([l_pos, r_pos], dim=0).view(2 * batch_size, 1)

        neg_mask = self._correlated_mask(batch_size, reps.device)
        negatives = sim_matrix[neg_mask].view(2 * batch_size, -1)

        logits = torch.cat((positives, negatives), dim=1) / self.temperature
        labels = torch.zeros(2 * batch_size, device=reps.device, dtype=torch.long)
        return self.criterion(logits, labels) / (2.0 * batch_size)


class RankNContrastLoss(nn.Module):
    """Rank-N-Contrast (RnC) loss for continuous ordinal regression representations.

    Pulls embeddings of utterances with smaller continuous pronunciation score distance
    ``|y_i - y_j|`` closer than utterances with larger score distance ``|y_i - y_k|``
    (Zha et al., NeurIPS 2023), ordering the latent space smoothly from low to high bands.
    """

    def __init__(
        self,
        temperature: float = 2.0,
        target_weights: tuple[float, ...] = (0.40, 0.25, 0.10, 0.25),
    ) -> None:
        super().__init__()
        self.temperature = float(temperature)
        self.register_buffer(
            "target_weights",
            torch.tensor(target_weights, dtype=torch.float32),
            persistent=False,
        )

    def forward(self, embeddings: torch.Tensor, targets: torch.Tensor) -> torch.Tensor:
        """Compute RnC loss on ``embeddings: (B, D)`` and ``targets: (B, K)`` (AMP-safe float32)."""
        bsz = embeddings.shape[0]
        if bsz < 3:
            return embeddings.new_zeros((), dtype=torch.float32)

        with torch.amp.autocast(device_type=embeddings.device.type, enabled=False):
            emb = F.normalize(embeddings.float(), dim=-1)  # (B, D)
            y = targets.float()
            if y.ndim == 1:
                y = y.unsqueeze(-1)

            # Weighted L1 label distance matrix (B, B)
            if y.shape[1] == self.target_weights.numel():
                weights = self.target_weights.to(device=y.device, dtype=y.dtype)
                label_diffs = torch.abs(y.unsqueeze(1) - y.unsqueeze(0))  # (B, B, K)
                label_dist = (label_diffs * weights.view(1, 1, -1)).sum(dim=-1)
            else:
                label_dist = torch.abs(y.unsqueeze(1) - y.unsqueeze(0)).mean(dim=-1)

            # Scaled cosine similarity matrix (B, B) in full float32
            logits = torch.matmul(emb, emb.transpose(0, 1)).float() / self.temperature

            eye = torch.eye(bsz, device=emb.device, dtype=torch.bool)
            logits_masked = logits.masked_fill(eye, -1e9)
            row_max = logits_masked.max(dim=1, keepdim=True).values.detach()
            exp_logits = torch.exp(logits - row_max).masked_fill(eye, 0.0)  # (B, B)

            not_self_k = (~eye).unsqueeze(1)  # (B, 1, B)
            harder_or_equal = (label_dist.unsqueeze(1) >= (label_dist.unsqueeze(2) - 1e-6)) & not_self_k
            denom = (exp_logits.unsqueeze(1) * harder_or_equal.to(exp_logits.dtype)).sum(dim=-1).clamp(min=1e-12)

            log_prob = (logits - row_max) - torch.log(denom)  # (B, B)
            valid_pairs = ~eye
            loss = -log_prob[valid_pairs].mean()
            return loss


class CompletenessHardNegativeLoss(nn.Module):
    """Margin-based contrastive penalty pushing incomplete hard negatives away from full speech."""

    def __init__(self, margin: float = 0.35) -> None:
        super().__init__()
        self.margin = float(margin)

    def forward(
        self,
        z_anchor: torch.Tensor,
        z_positive: torch.Tensor,
        z_hard_negative: torch.Tensor,
    ) -> torch.Tensor:
        a = F.normalize(z_anchor.float(), dim=-1)
        p = F.normalize(z_positive.float(), dim=-1)
        n = F.normalize(z_hard_negative.float(), dim=-1)
        sim_pos = (a * p).sum(dim=-1)
        sim_neg = (a * n).sum(dim=-1)
        return F.relu(sim_neg - sim_pos + self.margin).mean()


class MultiTargetRegressionLoss(nn.Module):
    """Multi-output regression loss supporting smooth_l1, mse, l1, ccc_mse, and optional RnC."""

    def __init__(
        self,
        loss_fn: str = "smooth_l1",
        smooth_l1_beta: float = 0.5,
        ccc_weight: float = 0.5,
        rnc_weight: float = 0.0,
        rnc_temperature: float = 2.0,
        target_names: tuple[str, ...] = ("accuracy", "fluency", "completeness", "prosodic"),
    ) -> None:
        super().__init__()
        self.loss_name = loss_fn.lower().strip()
        self.ccc_weight = float(ccc_weight)
        self.rnc_weight = float(rnc_weight)
        self.target_names = target_names
        self.rnc_loss = RankNContrastLoss(temperature=rnc_temperature) if self.rnc_weight > 0 else None

        if self.loss_name == "smooth_l1":
            self.fn: nn.Module = nn.SmoothL1Loss(reduction="none", beta=smooth_l1_beta)
        elif self.loss_name in ("mse", "ccc_mse", "ccc_mse_rnc"):
            self.fn = nn.MSELoss(reduction="none")
        elif self.loss_name == "l1":
            self.fn = nn.L1Loss(reduction="none")
        else:
            raise ValueError(f"Unsupported regression loss: {loss_fn!r}")

    @staticmethod
    def _batch_ccc_loss(preds: torch.Tensor, targets: torch.Tensor) -> torch.Tensor:
        """Compute mean (1 - CCC) over targets with non-zero batch variance."""
        losses = []
        for col in range(targets.shape[1]):
            t = targets[:, col]
            p = preds[:, col]
            var_t = torch.var(t, unbiased=False)
            if var_t < 1e-6:
                continue
            mean_t = torch.mean(t)
            mean_p = torch.mean(p)
            var_p = torch.var(p, unbiased=False)
            cov = torch.mean((t - mean_t) * (p - mean_p))
            ccc = (2.0 * cov) / (var_t + var_p + (mean_t - mean_p).square() + 1e-8)
            losses.append(1.0 - ccc)
        if not losses:
            return preds.new_zeros((), dtype=torch.float32)
        return torch.stack(losses).mean()

    def forward(
        self,
        preds: torch.Tensor,
        targets: torch.Tensor,
        embeddings: torch.Tensor | None = None,
    ) -> tuple[torch.Tensor, dict[str, float]]:
        p_f = preds.float()
        t_f = targets.float()
        elem_loss = self.fn(p_f, t_f)  # (B, 4)
        per_target = elem_loss.mean(dim=0)
        total = per_target.mean()

        if self.loss_name in ("ccc_mse", "ccc_mse_rnc") and t_f.shape[0] >= 4:
            total = total + self.ccc_weight * self._batch_ccc_loss(p_f, t_f)

        rnc_val = 0.0
        if self.rnc_loss is not None and embeddings is not None and t_f.shape[0] >= 3:
            rnc_t = self.rnc_loss(embeddings, t_f)
            total = total + self.rnc_weight * rnc_t
            rnc_val = float(rnc_t.detach().item())

        breakdown = {
            name: float(per_target[idx].detach().item())
            for idx, name in enumerate(self.target_names)
        }
        if self.rnc_loss is not None:
            breakdown["rnc"] = rnc_val
        return total, breakdown
