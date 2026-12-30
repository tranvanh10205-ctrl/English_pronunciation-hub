"""3-stage 1D-CNN temporal encoder adapted from TS-TCC base_Model for speech log-Mel."""

from __future__ import annotations

from typing import Sequence

import torch
from torch import nn


def _conv_out_len(length: torch.Tensor | int, kernel_size: int, stride: int, padding: int) -> torch.Tensor | int:
    return (length + 2 * padding - kernel_size) // stride + 1


class SpeechConvEncoder(nn.Module):
    """Maps ``(B, input_channels, T)`` log-Mel tensors to ``(B, final_out_channels, T')``."""

    def __init__(
        self,
        input_channels: int = 80,
        channels: Sequence[int] = (64, 128, 128),
        kernel_size: int = 8,
        stride: int = 2,
        dropout: float = 0.25,
    ) -> None:
        super().__init__()
        if len(channels) != 3:
            raise ValueError(f"Expected 3 encoder channel widths, got {list(channels)}")

        c1, c2, c3 = int(channels[0]), int(channels[1]), int(channels[2])
        self.kernel_size = int(kernel_size)
        self.stride = int(stride)
        self.pad1 = self.kernel_size // 2
        self.final_out_channels = c3

        self.conv_block1 = nn.Sequential(
            nn.Conv1d(input_channels, c1, kernel_size=self.kernel_size, stride=self.stride, bias=False, padding=self.pad1),
            nn.BatchNorm1d(c1),
            nn.ReLU(inplace=True),
            nn.MaxPool1d(kernel_size=2, stride=2, padding=1),
            nn.Dropout(dropout),
        )
        self.conv_block2 = nn.Sequential(
            nn.Conv1d(c1, c2, kernel_size=8, stride=1, bias=False, padding=4),
            nn.BatchNorm1d(c2),
            nn.ReLU(inplace=True),
            nn.MaxPool1d(kernel_size=2, stride=2, padding=1),
        )
        self.conv_block3 = nn.Sequential(
            nn.Conv1d(c2, c3, kernel_size=8, stride=1, bias=False, padding=4),
            nn.BatchNorm1d(c3),
            nn.ReLU(inplace=True),
            nn.MaxPool1d(kernel_size=2, stride=2, padding=1),
        )

    def downsample_lengths(self, valid_lengths: torch.Tensor, max_out_len: int) -> torch.Tensor:
        """Compute exact valid output frame counts after the 3 conv+pool blocks."""
        l1 = _conv_out_len(valid_lengths, self.kernel_size, self.stride, self.pad1)
        l1 = _conv_out_len(l1, 2, 2, 1)
        l2 = _conv_out_len(l1, 8, 1, 4)
        l2 = _conv_out_len(l2, 2, 2, 1)
        l3 = _conv_out_len(l2, 8, 1, 4)
        l3 = _conv_out_len(l3, 2, 2, 1)
        return l3.clamp(min=1, max=max_out_len)

    def downsample_mask(self, valid_mask: torch.Tensor | None, out_seq_len: int) -> tuple[torch.Tensor, torch.Tensor]:
        """Downsample ``(B, T_in)`` boolean mask to ``(B, T_out)`` and ``(B,)`` lengths."""
        if valid_mask is None:
            raise ValueError("valid_mask cannot be None in downsample_mask")
        in_lengths = valid_mask.long().sum(dim=1).clamp(min=1)
        out_lengths = self.downsample_lengths(in_lengths, max_out_len=out_seq_len)
        idx = torch.arange(out_seq_len, device=valid_mask.device).unsqueeze(0)
        out_mask = idx < out_lengths.unsqueeze(1)
        return out_mask, out_lengths

    def forward(
        self, x_in: torch.Tensor, valid_mask: torch.Tensor | None = None
    ) -> tuple[torch.Tensor, torch.Tensor | None, torch.Tensor | None]:
        x = self.conv_block1(x_in)
        x = self.conv_block2(x)
        x = self.conv_block3(x)

        if valid_mask is None:
            return x, None, None
        out_mask, out_lengths = self.downsample_mask(valid_mask, out_seq_len=x.shape[2])
        return x, out_mask, out_lengths
