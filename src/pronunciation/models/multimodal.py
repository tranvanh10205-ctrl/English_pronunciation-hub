"""Stage 2 multimodal pronunciation model fusing Wav2Vec2+TS-TCC+BiGRU with CTC alignment."""

from __future__ import annotations

from typing import Any

import torch
import torch.nn.functional as F
from torch import nn

from .encoder import SpeechConvEncoder
from .loss import CompletenessHardNegativeLoss, NTXentLoss
from .tc import TemporalContrasting
from .ts_tcc import MaskedAttentionPooling


class SpeechW2V2FusionModel(nn.Module):
    """Fuses Wav2Vec2 sequential representations (with TS-TCC SSL) and CTC alignment stats."""

    supports_align_features = True

    def __init__(
        self,
        input_channels: int = 768,
        encoder_channels: tuple[int, ...] = (128, 128, 128),
        kernel_size: int = 5,
        stride: int = 1,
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
        align_dim: int = 12,
        align_proj_dim: int = 32,
        head_hidden_dim: int = 128,
        head_dropout: float = 0.25,
        num_targets: int = 4,
    ) -> None:
        super().__init__()
        self.lambda_tc = float(lambda_tc)
        self.lambda_cc = float(lambda_cc)
        self.align_dim = int(align_dim)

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
        self.hn_loss = CompletenessHardNegativeLoss(margin=0.35)

        self.seq_gru = nn.GRU(
            input_size=c_out,
            hidden_size=c_out // 2,
            num_layers=2,
            batch_first=True,
            bidirectional=True,
            dropout=head_dropout,
        )
        self.seq_norm = nn.LayerNorm(c_out)
        self.pooling = MaskedAttentionPooling(c_out)

        self.align_mlp = nn.Sequential(
            nn.Linear(self.align_dim, align_proj_dim),
            nn.LayerNorm(align_proj_dim),
            nn.ReLU(inplace=True),
            nn.Dropout(0.2),
        )
        self.regression_head = nn.Sequential(
            nn.Linear(c_out + align_proj_dim, head_hidden_dim),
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
        hard_neg: torch.Tensor | None = None,
        hard_neg_mask: torch.Tensor | None = None,
        lambda_hn: float = 0.0,
    ) -> dict[str, torch.Tensor]:
        feat1, _, out_lengths = self.encoder(aug1, valid_mask=valid_mask)
        feat2, _, _ = self.encoder(aug2, valid_mask=valid_mask)

        feat1 = F.normalize(feat1, dim=1)
        feat2 = F.normalize(feat2, dim=1)

        nce1, zis = self.temporal_contrasting(feat1, feat2, valid_lengths=out_lengths)
        nce2, zjs = self.temporal_contrasting(feat2, feat1, valid_lengths=out_lengths)
        cc_loss = self.nt_xent(zis, zjs)

        tc_loss = nce1 + nce2
        hn_loss = zis.new_zeros((), dtype=torch.float32)
        if hard_neg is not None and lambda_hn > 0.0:
            feat_hn, _, hn_lengths = self.encoder(hard_neg, valid_mask=hard_neg_mask)
            feat_hn = F.normalize(feat_hn, dim=1)
            _, z_hn = self.temporal_contrasting(feat_hn, feat_hn, valid_lengths=hn_lengths)
            hn_loss = self.hn_loss(zis, zjs, z_hn)

        total_loss = self.lambda_tc * tc_loss + self.lambda_cc * cc_loss + float(lambda_hn) * hn_loss
        return {
            "loss": total_loss,
            "tc_loss": tc_loss,
            "cc_loss": cc_loss,
            "hn_loss": hn_loss,
            "nce1": nce1,
            "nce2": nce2,
            "zis": zis,
            "zjs": zjs,
        }

    def forward(
        self,
        features: torch.Tensor,
        valid_mask: torch.Tensor | None = None,
        align_features: torch.Tensor | None = None,
    ) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
        feat_seq, out_mask, _ = self.encoder(features, valid_mask=valid_mask)
        rnn_in = feat_seq.transpose(1, 2)
        rnn_out, _ = self.seq_gru(rnn_in)
        seq_normed = self.seq_norm(rnn_in + rnn_out).transpose(1, 2)
        pooled = self.pooling(seq_normed, valid_mask=out_mask)

        if align_features is None:
            align_features = features.new_zeros((features.shape[0], self.align_dim))
        align_emb = self.align_mlp(align_features)
        joint = torch.cat([pooled, align_emb], dim=-1)
        preds = self.regression_head(joint)
        return preds, joint, seq_normed

    def set_encoder_trainable(self, trainable: bool) -> None:
        for param in self.encoder.parameters():
            param.requires_grad = trainable


def build_w2v2_fusion_from_configs(cfg: dict[str, Any]) -> SpeechW2V2FusionModel:
    m = cfg["model"]
    enc = m["encoder"]
    tc = m["temporal_contrasting"]
    cc = m["contextual_contrasting"]
    lw = m["loss_weights"]
    rh = m["regression_head"]
    return SpeechW2V2FusionModel(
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
        align_dim=int(m.get("align_dim", 12)),
        head_hidden_dim=int(rh["hidden_dim"]),
        head_dropout=float(rh["dropout"]),
        num_targets=int(rh["num_targets"]),
    )
