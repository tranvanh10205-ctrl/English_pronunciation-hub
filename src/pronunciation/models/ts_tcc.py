"""Complete speech-adapted TS-TCC model with 4-target pronunciation regression head."""

from __future__ import annotations

from typing import Any

import torch
import torch.nn.functional as F
from torch import nn

from .encoder import SpeechConvEncoder
from .loss import NTXentLoss
from .tc import TemporalContrasting


class MaskedAttentionPooling(nn.Module):
    """Attention pooling over ``(B, C, T')`` that ignores padded time steps."""

    def __init__(self, channels: int) -> None:
        super().__init__()
        self.score_proj = nn.Sequential(
            nn.Linear(channels, max(16, channels // 2)),
            nn.Tanh(),
            nn.Linear(max(16, channels // 2), 1),
        )

    def forward(self, x: torch.Tensor, valid_mask: torch.Tensor | None = None) -> torch.Tensor:
        # x: (B, C, T') -> (B, T', C)
        x_seq = x.transpose(1, 2)
        scores = self.score_proj(x_seq).squeeze(-1)  # (B, T')
        if valid_mask is not None:
            neg_val = torch.finfo(scores.dtype).min
            scores = scores.masked_fill(~valid_mask, neg_val)
        weights = F.softmax(scores, dim=-1).unsqueeze(-1)  # (B, T', 1)
        return torch.sum(x_seq * weights, dim=1)  # (B, C)


class PronunciationTSTCC(nn.Module):
    """Speech-adapted TS-TCC model supporting SSL pretraining and 4-target regression."""

    def __init__(
        self,
        input_channels: int = 80,
        encoder_channels: tuple[int, ...] = (64, 128, 128),
        kernel_size: int = 8,
        stride: int = 2,
        encoder_dropout: float = 0.25,
        tc_hidden_dim: int = 100,
        tc_timesteps: int = 8,
        transformer_depth: int = 4,
        transformer_heads: int = 4,
        transformer_mlp_dim: int = 64,
        tc_dropout: float = 0.1,
        temperature: float = 0.2,
        use_cosine_similarity: bool = True,
        projection_norm: str = "layernorm",
        lambda_tc: float = 1.0,
        lambda_cc: float = 0.7,
        head_hidden_dim: int = 128,
        head_dropout: float = 0.25,
        num_targets: int = 4,
        use_bigru_head: bool = False,
        bigru_hidden_dim: int = 64,
        bigru_layers: int = 2,
    ) -> None:
        super().__init__()
        self.lambda_tc = float(lambda_tc)
        self.lambda_cc = float(lambda_cc)
        self.use_bigru_head = bool(use_bigru_head)

        self.encoder = SpeechConvEncoder(
            input_channels=input_channels,
            channels=encoder_channels,
            kernel_size=kernel_size,
            stride=stride,
            dropout=encoder_dropout,
        )
        c_out = self.encoder.final_out_channels

        self.temporal_contrasting = TemporalContrasting(
            num_channels=c_out,
            hidden_dim=tc_hidden_dim,
            timesteps=tc_timesteps,
            transformer_depth=transformer_depth,
            transformer_heads=transformer_heads,
            transformer_mlp_dim=transformer_mlp_dim,
            dropout=tc_dropout,
            projection_norm=projection_norm,
        )
        self.nt_xent = NTXentLoss(
            temperature=temperature,
            use_cosine_similarity=use_cosine_similarity,
        )

        self.seq_gru: nn.GRU | None = None
        self.seq_norm: nn.LayerNorm | None = None
        if self.use_bigru_head:
            if bigru_hidden_dim * 2 != c_out:
                raise ValueError(
                    f"Residual BiGRU requires 2*bigru_hidden_dim ({2*bigru_hidden_dim}) == encoder out ({c_out})"
                )
            self.seq_gru = nn.GRU(
                input_size=c_out,
                hidden_size=bigru_hidden_dim,
                num_layers=bigru_layers,
                batch_first=True,
                bidirectional=True,
                dropout=head_dropout if bigru_layers > 1 else 0.0,
            )
            self.seq_norm = nn.LayerNorm(c_out)

        self.pooling = MaskedAttentionPooling(c_out)
        self.regression_head = nn.Sequential(
            nn.Linear(c_out, head_hidden_dim),
            nn.LayerNorm(head_hidden_dim),
            nn.ReLU(inplace=True),
            nn.Dropout(head_dropout),
            nn.Linear(head_hidden_dim, num_targets),
        )

    def forward_pretrain(
        self,
        aug1: torch.Tensor,
        aug2: torch.Tensor,
        valid_mask: torch.Tensor | None = None,
    ) -> dict[str, torch.Tensor]:
        """Run dual-view TS-TCC self-supervised forward pass (TC + CC losses)."""
        feat1, _, out_lengths = self.encoder(aug1, valid_mask=valid_mask)
        feat2, _, _ = self.encoder(aug2, valid_mask=valid_mask)

        # Normalize along channel dim exactly as in upstream TS-TCC trainer.py
        feat1 = F.normalize(feat1, dim=1)
        feat2 = F.normalize(feat2, dim=1)

        nce1, zis = self.temporal_contrasting(feat1, feat2, valid_lengths=out_lengths)
        nce2, zjs = self.temporal_contrasting(feat2, feat1, valid_lengths=out_lengths)
        cc_loss = self.nt_xent(zis, zjs)

        tc_loss = nce1 + nce2
        total_loss = self.lambda_tc * tc_loss + self.lambda_cc * cc_loss
        return {
            "loss": total_loss,
            "tc_loss": tc_loss,
            "cc_loss": cc_loss,
            "nce1": nce1,
            "nce2": nce2,
            "zis": zis,
            "zjs": zjs,
        }

    def forward(
        self,
        features: torch.Tensor,
        valid_mask: torch.Tensor | None = None,
    ) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
        """Run supervised/fine-tune regression forward pass -> ``(preds, pooled, feat_seq)``."""
        feat_seq, out_mask, _ = self.encoder(features, valid_mask=valid_mask)
        seq_for_pool = feat_seq
        if self.seq_gru is not None and self.seq_norm is not None:
            rnn_in = feat_seq.transpose(1, 2)  # (B, T', C)
            rnn_out, _ = self.seq_gru(rnn_in)
            seq_normed = self.seq_norm(rnn_in + rnn_out)
            seq_for_pool = seq_normed.transpose(1, 2)  # (B, C, T')
        pooled = self.pooling(seq_for_pool, valid_mask=out_mask)
        preds = self.regression_head(pooled)
        return preds, pooled, seq_for_pool

    def set_encoder_trainable(self, trainable: bool) -> None:
        """Freeze or unfreeze encoder parameters (for linear probe vs fine-tuning)."""
        for param in self.encoder.parameters():
            param.requires_grad = trainable


def build_model_from_configs(cfg: dict[str, Any]) -> PronunciationTSTCC:
    """Instantiate ``PronunciationTSTCC`` from merged project YAML configs."""
    m = cfg["model"]
    enc = m["encoder"]
    tc = m["temporal_contrasting"]
    cc = m["contextual_contrasting"]
    lw = m["loss_weights"]
    rh = m["regression_head"]

    return PronunciationTSTCC(
        input_channels=int(m["input_channels"]),
        encoder_channels=tuple(int(c) for c in enc["channels"]),
        kernel_size=int(enc["kernel_size"]),
        stride=int(enc["stride"]),
        encoder_dropout=float(enc["dropout"]),
        tc_hidden_dim=int(tc["hidden_dim"]),
        tc_timesteps=int(tc["timesteps"]),
        transformer_depth=int(tc["transformer_depth"]),
        transformer_heads=int(tc["transformer_heads"]),
        transformer_mlp_dim=int(tc["transformer_mlp_dim"]),
        tc_dropout=float(tc["dropout"]),
        temperature=float(cc["temperature"]),
        use_cosine_similarity=bool(cc["use_cosine_similarity"]),
        projection_norm=str(cc.get("projection_norm", "layernorm")),
        lambda_tc=float(lw["lambda_tc"]),
        lambda_cc=float(lw["lambda_cc"]),
        head_hidden_dim=int(rh["hidden_dim"]),
        head_dropout=float(rh["dropout"]),
        num_targets=int(rh["num_targets"]),
        use_bigru_head=bool(rh.get("use_bigru_head", False)),
        bigru_hidden_dim=int(rh.get("bigru_hidden_dim", 64)),
        bigru_layers=int(rh.get("bigru_layers", 2)),
    )
