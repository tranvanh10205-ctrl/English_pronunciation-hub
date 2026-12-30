"""Speech-safe weak/strong augmentations & Phase 4 pronunciation-preserving augmentations.

Fixes upstream ``permutation()`` single-channel overwrite (``pat[0, warp]`` ->
``pat[:, warp]``), vectorizes noise/masking tensors via PyTorch, and provides
Phase 4 Pronunciation-Preserving views + Completeness Hard Negative synthesis.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import torch


class SpeechContrastiveAugmenter:
    """Generates correlated weak (aug1) and strong (aug2) views of log-Mel or W2V2 tensors."""

    def __init__(self, cfg: dict[str, Any], seed: int | None = None) -> None:
        self.weak_noise_std = float(cfg.get("weak_noise_std", 0.02))
        self.weak_gain_db = float(cfg.get("weak_gain_db", 1.5))
        self.strong_freq_mask_param = int(cfg.get("strong_freq_mask_param", 12))
        self.strong_time_mask_param = int(cfg.get("strong_time_mask_param", 40))
        self.strong_num_masks = int(cfg.get("strong_num_masks", 2))
        self.strong_max_segments = int(cfg.get("strong_max_segments", 6))
        self.strong_noise_std = float(cfg.get("strong_noise_std", 0.05))
        self.rng = np.random.default_rng(seed)
        self.torch_gen = torch.Generator()
        if seed is not None:
            self.torch_gen.manual_seed(int(seed))

    def _apply_weak(self, x: torch.Tensor, vlen: int) -> torch.Tensor:
        out = x.clone()
        if vlen <= 0:
            return out
        gain_shift = float(self.rng.uniform(-0.1, 0.1) * (self.weak_gain_db / 1.5))
        noise = torch.randn(
            (out.shape[0], vlen), generator=self.torch_gen, dtype=out.dtype
        ).to(device=out.device) * self.weak_noise_std
        out[:, :vlen] = out[:, :vlen] + gain_shift + noise
        if vlen < out.shape[1]:
            out[:, vlen:] = 0.0
        return out

    def _permute_valid_segments(self, x: torch.Tensor, vlen: int) -> torch.Tensor:
        if vlen < 8 or self.strong_max_segments <= 1:
            return x
        num_segs = int(self.rng.integers(1, self.strong_max_segments + 1))
        if num_segs <= 1 or vlen <= num_segs + 1:
            return x

        split_points = self.rng.choice(np.arange(1, vlen - 1), size=num_segs - 1, replace=False)
        split_points.sort()
        orig_steps = np.arange(vlen)
        splits = np.split(orig_steps, split_points)
        perm_order = self.rng.permutation(len(splits))
        warp = np.concatenate([splits[idx] for idx in perm_order])
        warp_t = torch.from_numpy(warp).to(device=x.device, dtype=torch.long)

        out = x.clone()
        out[:, :vlen] = x[:, warp_t]
        return out

    def _apply_spec_masks(self, x: torch.Tensor, vlen: int, max_time_frac: float = 0.25) -> torch.Tensor:
        out = x.clone()
        n_mels = out.shape[0]
        for _ in range(self.strong_num_masks):
            if self.strong_freq_mask_param > 0 and n_mels > 1:
                f_width = int(self.rng.integers(0, min(self.strong_freq_mask_param, n_mels) + 1))
                if f_width > 0:
                    f0 = int(self.rng.integers(0, n_mels - f_width + 1))
                    out[f0 : f0 + f_width, :vlen] = 0.0
            if self.strong_time_mask_param > 0 and vlen > 1:
                t_max = min(self.strong_time_mask_param, max(1, int(vlen * max_time_frac)))
                t_width = int(self.rng.integers(0, t_max + 1))
                if t_width > 0:
                    t0 = int(self.rng.integers(0, vlen - t_width + 1))
                    out[:, t0 : t0 + t_width] = 0.0
        return out

    def _apply_strong(self, x: torch.Tensor, vlen: int) -> torch.Tensor:
        if vlen <= 0:
            return x.clone()
        out = self._permute_valid_segments(x, vlen)
        out = self._apply_spec_masks(out, vlen)
        noise = torch.randn(
            (out.shape[0], vlen), generator=self.torch_gen, dtype=out.dtype
        ).to(device=out.device) * self.strong_noise_std
        out[:, :vlen] = out[:, :vlen] + noise
        if vlen < out.shape[1]:
            out[:, vlen:] = 0.0
        return out

    def augment_sample(self, spec: torch.Tensor, valid_length: int) -> tuple[torch.Tensor, torch.Tensor]:
        """Generate ``(weak_view, strong_view)`` for a single ``(C, T)`` spectrogram."""
        if spec.ndim != 2:
            raise ValueError(f"Expected 2D (C, T) tensor, got {tuple(spec.shape)}")
        vlen = int(max(0, min(valid_length, spec.shape[1])))
        return self._apply_weak(spec, vlen), self._apply_strong(spec, vlen)

    def augment_batch(
        self, batch_specs: torch.Tensor, valid_lengths: torch.Tensor | None = None
    ) -> tuple[torch.Tensor, torch.Tensor]:
        """Generate ``(weak_batch, strong_batch)`` vectorized across noise and masking."""
        if batch_specs.ndim != 3:
            raise ValueError(f"Expected 3D (B, C, T) tensor, got {tuple(batch_specs.shape)}")
        bsz, _, max_t = batch_specs.shape
        vlens = (
            valid_lengths.to(dtype=torch.long)
            if valid_lengths is not None
            else torch.full((bsz,), max_t, dtype=torch.long)
        )
        frame_idx = torch.arange(max_t, device=batch_specs.device).unsqueeze(0)
        valid_mask = (frame_idx < vlens.to(batch_specs.device).unsqueeze(1)).unsqueeze(1)  # (B, 1, T)

        gain_shifts = torch.from_numpy(
            (self.rng.uniform(-0.1, 0.1, size=(bsz, 1, 1)) * (self.weak_gain_db / 1.5)).astype(np.float32)
        ).to(device=batch_specs.device, dtype=batch_specs.dtype)
        weak_noise = (
            torch.randn(batch_specs.shape, generator=self.torch_gen, dtype=batch_specs.dtype).to(batch_specs.device)
            * self.weak_noise_std
        )
        weak_batch = torch.where(valid_mask, batch_specs + gain_shifts + weak_noise, torch.zeros_like(batch_specs))

        strong_list = []
        for idx in range(bsz):
            vlen = int(max(0, min(int(vlens[idx].item()), max_t)))
            s = self._permute_valid_segments(batch_specs[idx], vlen)
            s = self._apply_spec_masks(s, vlen)
            strong_list.append(s)
        strong_batch = torch.stack(strong_list, dim=0)
        strong_noise = (
            torch.randn(batch_specs.shape, generator=self.torch_gen, dtype=batch_specs.dtype).to(batch_specs.device)
            * self.strong_noise_std
        )
        strong_batch = torch.where(valid_mask, strong_batch + strong_noise, torch.zeros_like(strong_batch))
        return weak_batch, strong_batch


class PronunciationPreservingAugmenter(SpeechContrastiveAugmenter):
    """Phase 4 augmenter preserving formant & coda-consonant cues while varying mic/room traits.

    - Weak view (`aug1`): gentle gain + SNR-calibrated room noise + mild channel tilt (mic EQ).
    - Strong view (`aug2`): bounded SpecAugment (`<= 15%` time mask so final stops stay intact)
      + short-segment permutation synchronized across all channels.
    - Hard Negative (`make_completeness_hard_negative`): same-speaker utterance with 15%-55%
      contiguous speech segment dropped to train Completeness-Aware Contrasting.
    """

    def __init__(self, cfg: dict[str, Any], seed: int | None = None) -> None:
        super().__init__(cfg, seed=seed)
        self.mic_tilt_std = float(cfg.get("mic_tilt_std", 0.04))
        self.max_time_mask_frac = float(cfg.get("max_time_mask_frac", 0.15))

    def augment_batch(
        self, batch_specs: torch.Tensor, valid_lengths: torch.Tensor | None = None
    ) -> tuple[torch.Tensor, torch.Tensor]:
        if batch_specs.ndim != 3:
            raise ValueError(f"Expected 3D (B, C, T) tensor, got {tuple(batch_specs.shape)}")
        bsz, n_ch, max_t = batch_specs.shape
        vlens = (
            valid_lengths.to(dtype=torch.long)
            if valid_lengths is not None
            else torch.full((bsz,), max_t, dtype=torch.long)
        )
        frame_idx = torch.arange(max_t, device=batch_specs.device).unsqueeze(0)
        valid_mask = (frame_idx < vlens.to(batch_specs.device).unsqueeze(1)).unsqueeze(1)

        # Weak view: device-invariant mild gain + linear channel EQ tilt + room noise
        gain_shifts = torch.from_numpy(
            (self.rng.uniform(-0.08, 0.08, size=(bsz, 1, 1)) * (self.weak_gain_db / 1.5)).astype(np.float32)
        ).to(device=batch_specs.device, dtype=batch_specs.dtype)
        # Smooth channel tilt across feature dimension (simulates microphone response without shifting formants)
        tilt_slope = torch.from_numpy(
            self.rng.normal(0.0, self.mic_tilt_std, size=(bsz, 1, 1)).astype(np.float32)
        ).to(device=batch_specs.device, dtype=batch_specs.dtype)
        ch_axis = torch.linspace(-1.0, 1.0, steps=n_ch, device=batch_specs.device, dtype=batch_specs.dtype).view(
            1, n_ch, 1
        )
        mic_tilt = tilt_slope * ch_axis
        weak_noise = (
            torch.randn(batch_specs.shape, generator=self.torch_gen, dtype=batch_specs.dtype).to(batch_specs.device)
            * self.weak_noise_std
        )
        weak_batch = torch.where(
            valid_mask, batch_specs + gain_shifts + mic_tilt + weak_noise, torch.zeros_like(batch_specs)
        )

        # Strong view: pronunciation-preserving bounded masks + synchronized permutation
        strong_list = []
        for idx in range(bsz):
            vlen = int(max(0, min(int(vlens[idx].item()), max_t)))
            s = self._permute_valid_segments(batch_specs[idx], vlen)
            s = self._apply_spec_masks(s, vlen, max_time_frac=self.max_time_mask_frac)
            strong_list.append(s)
        strong_batch = torch.stack(strong_list, dim=0)
        strong_noise = (
            torch.randn(batch_specs.shape, generator=self.torch_gen, dtype=batch_specs.dtype).to(batch_specs.device)
            * self.strong_noise_std
        )
        strong_batch = torch.where(valid_mask, strong_batch + strong_noise, torch.zeros_like(batch_specs))
        return weak_batch, strong_batch

    def make_completeness_hard_negative(
        self,
        batch_specs: torch.Tensor,
        valid_lengths: torch.Tensor,
        min_drop_frac: float = 0.20,
        max_drop_frac: float = 0.55,
    ) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
        """Drop a contiguous 20%-55% segment per sample to form same-speaker Incomplete Hard Negatives.

        Returns ``(hard_neg_specs, hard_neg_mask, keep_ratios)``.
        """
        bsz, n_ch, max_t = batch_specs.shape
        out = torch.zeros_like(batch_specs)
        new_vlens = torch.zeros(bsz, dtype=torch.long, device=batch_specs.device)
        keep_ratios = torch.ones(bsz, dtype=torch.float32, device=batch_specs.device)

        for idx in range(bsz):
            vlen = int(max(4, min(int(valid_lengths[idx].item()), max_t)))
            drop_frac = float(self.rng.uniform(min_drop_frac, max_drop_frac))
            drop_len = max(1, min(vlen - 2, int(round(vlen * drop_frac))))
            # 60% drop suffix (stopped reading early), 40% drop interior phrase
            if float(self.rng.random()) < 0.60:
                kept = batch_specs[idx, :, : vlen - drop_len]
            else:
                cut_start = int(self.rng.integers(1, max(2, vlen - drop_len)))
                kept = torch.cat(
                    [batch_specs[idx, :, :cut_start], batch_specs[idx, :, cut_start + drop_len : vlen]],
                    dim=1,
                )
            klen = int(kept.shape[1])
            out[idx, :, :klen] = kept
            new_vlens[idx] = klen
            keep_ratios[idx] = float(klen) / float(max(1, vlen))

        frame_idx = torch.arange(max_t, device=batch_specs.device).unsqueeze(0)
        new_mask = frame_idx < new_vlens.unsqueeze(1)
        return out, new_mask, keep_ratios
