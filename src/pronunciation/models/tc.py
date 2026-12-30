"""Temporal Contrasting (TC) module adapted cleanly from upstream TS-TCC."""

from __future__ import annotations

import torch
import torch.nn.functional as F
from torch import nn

from .attention import SeqTransformer


class TemporalContrasting(nn.Module):
    """Cross-view autoregressive future-step InfoNCE prediction module."""

    def __init__(
        self,
        num_channels: int,
        hidden_dim: int = 100,
        timesteps: int = 8,
        transformer_depth: int = 4,
        transformer_heads: int = 4,
        transformer_mlp_dim: int = 64,
        dropout: float = 0.1,
        projection_norm: str = "layernorm",
    ) -> None:
        super().__init__()
        self.num_channels = int(num_channels)
        self.timestep = int(timesteps)
        self.Wk = nn.ModuleList([nn.Linear(hidden_dim, self.num_channels) for _ in range(self.timestep)])

        proj_hidden = max(16, self.num_channels // 2)
        proj_out = max(8, self.num_channels // 4)
        norm_layer: nn.Module
        if projection_norm.lower() == "batchnorm1d":
            norm_layer = nn.BatchNorm1d(proj_hidden)
        else:
            norm_layer = nn.LayerNorm(proj_hidden)

        self.projection_head = nn.Sequential(
            nn.Linear(hidden_dim, proj_hidden),
            norm_layer,
            nn.ReLU(inplace=True),
            nn.Linear(proj_hidden, proj_out),
        )

        self.seq_transformer = SeqTransformer(
            patch_size=self.num_channels,
            dim=hidden_dim,
            depth=transformer_depth,
            heads=transformer_heads,
            mlp_dim=transformer_mlp_dim,
            dropout=dropout,
        )

    def forward(
        self,
        features_aug1: torch.Tensor,
        features_aug2: torch.Tensor,
        valid_lengths: torch.Tensor | None = None,
    ) -> tuple[torch.Tensor, torch.Tensor]:
        """Compute cross-view temporal contrasting loss and contextual projection.

        Args:
            features_aug1: Normalized features ``(B, C, T')`` from view 1.
            features_aug2: Normalized features ``(B, C, T')`` from view 2.
            valid_lengths: Optional ``(B,)`` valid output frame counts so predictions
                never target padded frames.
        """
        z_aug1 = features_aug1.transpose(1, 2)  # (B, T', C)
        z_aug2 = features_aug2.transpose(1, 2)  # (B, T', C)
        batch, seq_len, _ = z_aug1.shape

        if valid_lengths is not None:
            usable_len = int(valid_lengths.min().item())
        else:
            usable_len = seq_len

        if usable_len < 2:
            raise ValueError(f"Sequence length after downsampling ({usable_len}) is too short for TC")

        effective_steps = min(self.timestep, usable_len - 1)
        max_t = usable_len - effective_steps
        t_sample = int(torch.randint(low=0, high=max_t, size=(1,), device=z_aug1.device).item())

        forward_seq = z_aug1[:, : t_sample + 1, :]
        c_t = self.seq_transformer(forward_seq)  # (B, hidden_dim)

        nce = z_aug1.new_zeros((), dtype=torch.float32)
        for i in range(effective_steps):
            target_step = z_aug2[:, t_sample + 1 + i, :]  # (B, C)
            pred_step = self.Wk[i](c_t)  # (B, C)
            # Compute logits in FP32 for AMP numerical stability
            logits = torch.mm(target_step.float(), pred_step.float().transpose(0, 1))
            log_probs = F.log_softmax(logits, dim=-1)
            nce = nce + torch.sum(torch.diag(log_probs))

        nce = nce / (-1.0 * batch * effective_steps)
        return nce, self.projection_head(c_t)
