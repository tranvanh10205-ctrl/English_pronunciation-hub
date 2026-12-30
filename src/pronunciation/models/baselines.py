"""Supervised baseline architectures for controlled Phase 7 comparisons."""

from __future__ import annotations

from typing import Any

import torch
from torch import nn

from .encoder import SpeechConvEncoder
from .ts_tcc import MaskedAttentionPooling


class SpeechCNNBiGRU(nn.Module):
    """Supervised CNN + BiGRU + MaskedAttentionPooling 4-target regression baseline."""

    def __init__(
        self,
        input_channels: int = 80,
        encoder_channels: tuple[int, ...] = (64, 128, 128),
        kernel_size: int = 8,
        stride: int = 2,
        encoder_dropout: float = 0.25,
        gru_hidden_dim: int = 64,
        gru_layers: int = 2,
        head_hidden_dim: int = 128,
        head_dropout: float = 0.25,
        num_targets: int = 4,
    ) -> None:
        super().__init__()
        self.encoder = SpeechConvEncoder(
            input_channels=input_channels,
            channels=encoder_channels,
            kernel_size=kernel_size,
            stride=stride,
            dropout=encoder_dropout,
        )
        c_out = self.encoder.final_out_channels
        self.gru = nn.GRU(
            input_size=c_out,
            hidden_size=gru_hidden_dim,
            num_layers=gru_layers,
            batch_first=True,
            bidirectional=True,
            dropout=encoder_dropout if gru_layers > 1 else 0.0,
        )
        rnn_out_dim = gru_hidden_dim * 2
        self.pooling = MaskedAttentionPooling(rnn_out_dim)
        self.regression_head = nn.Sequential(
            nn.Linear(rnn_out_dim, head_hidden_dim),
            nn.LayerNorm(head_hidden_dim),
            nn.ReLU(inplace=True),
            nn.Dropout(head_dropout),
            nn.Linear(head_hidden_dim, num_targets),
        )

    def forward(
        self,
        features: torch.Tensor,
        valid_mask: torch.Tensor | None = None,
    ) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
        feat_seq, out_mask, _ = self.encoder(features, valid_mask=valid_mask)
        # (B, C, T') -> (B, T', C)
        rnn_in = feat_seq.transpose(1, 2)
        rnn_out, _ = self.gru(rnn_in)
        rnn_seq = rnn_out.transpose(1, 2)  # (B, 2*H, T')
        pooled = self.pooling(rnn_seq, valid_mask=out_mask)
        preds = self.regression_head(pooled)
        return preds, pooled, rnn_seq

    def set_encoder_trainable(self, trainable: bool) -> None:
        for param in self.encoder.parameters():
            param.requires_grad = trainable


def build_cnn_bigru_from_configs(cfg: dict[str, Any]) -> SpeechCNNBiGRU:
    """Build ``SpeechCNNBiGRU`` matching encoder and head settings in ``cfg``."""
    m = cfg["model"]
    enc = m["encoder"]
    rh = m["regression_head"]
    return SpeechCNNBiGRU(
        input_channels=int(m["input_channels"]),
        encoder_channels=tuple(int(c) for c in enc["channels"]),
        kernel_size=int(enc["kernel_size"]),
        stride=int(enc["stride"]),
        encoder_dropout=float(enc["dropout"]),
        gru_hidden_dim=64,
        gru_layers=2,
        head_hidden_dim=int(rh["hidden_dim"]),
        head_dropout=float(rh["dropout"]),
        num_targets=int(rh["num_targets"]),
    )
