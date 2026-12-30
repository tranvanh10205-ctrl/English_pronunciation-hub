# TS-TCC Adaptation Specification (`references/TS-TCC/upstream/` -> `src/pronunciation/`)

This document records every meaningful architectural and engineering difference between the official TS-TCC upstream implementation (`references/TS-TCC/upstream/`, commit `15bdfd6eced6aeb6c638839828effe1b4b2ea391`) and our SpeechOcean762 English pronunciation assessment implementation under `src/pronunciation/`.

> **Status:** Implemented in **Phase 4** (`src/pronunciation/data/augmentations.py`, `src/pronunciation/models/*`) and verified via GPU smoke tests on NVIDIA GeForce RTX 4050 Laptop GPU.

---

## 1. Preserved Core TS-TCC Methodology (Invariant Contract)

Our implementation (`PronunciationTSTCC`) preserves the official TS-TCC self-supervised learning formulation:

1. **Dual-view representation learning:** Each input `(B, 80, 800)` log-Mel spectrogram produces a weak view (`aug1`) and a strong view (`aug2`) via `SpeechContrastiveAugmenter`.
2. **Temporal convolutional encoder:** `SpeechConvEncoder` retains the 3-block `Conv1d -> BatchNorm1d -> ReLU -> MaxPool1d` hierarchy outputting `(B, 128, T')`, followed by channel-wise L2 normalization (`F.normalize(features, dim=1)`) prior to `TC`.
3. **Temporal Contrasting (`TemporalContrasting` + `SeqTransformer`):**
   - Causal PreNorm Transformer (`depth=4`, `heads=4`, `mlp_dim=64`, learnable `c_token`) encodes `z_aug1[:, :t_sample+1, :]` into `c_t` and predicts `k = 1..K` future latent steps of `z_aug2` via linear heads `Wk[i](c_t)`.
   - Symmetric cross-view InfoNCE loss (`nce1 + nce2`, `lambda_tc = 1.0`).
4. **Contextual Contrasting (`NTXentLoss`):**
   - Nonlinear `projection_head` maps `c_t` (`100` -> `64` -> `32` dims).
   - `NTXentLoss` computes temperature-scaled cosine cross-entropy (`temperature = 0.2`, `lambda_cc = 0.7`) across `(zis, zjs)`.
5. **Pretraining -> Downstream Modes:** Supports `self_supervised` pretraining, `fine_tune`, `linear_probe` (`set_encoder_trainable(False)`), and `supervised` baseline training.

---

## 2. Implemented Architectural & Engineering Differences

| Component | Upstream TS-TCC | SpeechOcean762 Adaptation (`src/pronunciation/`) | Rationale |
| --- | --- | --- | --- |
| **Input & Temporal Dimensions** | `(B, 1 or 9, T)` raw 1D sensor/EEG signals (`T=128..3000`) | `(B, 80, 800)` standardized log-Mel spectrograms (`16 kHz`, `10 ms` hop) + `valid_mask (B, 800)` | Speech phonetic/prosodic cues reside in time-frequency structure; `800` frames (`8.0s`) covers `96.34%` of SpeechOcean762 utterances untruncated. |
| **Backbone Stride & Downsampled `T'`** | `HAR`: `kernel_size=8, stride=1`; `sleepEDF`: `kernel_size=25, stride=3` | `SpeechConvEncoder`: `channels=[64, 128, 128]`, `kernel_size=8, stride=2` -> `T'=52` for `800` frames (`T'_min=12` for shortest `160`-frame utterance) | Keeps `T'_min = 12 > TC.timesteps = 8` for every utterance while compressing sequence length to `52` steps for efficient RTX 4050 training. |
| **Valid-Length Propagation** | None (assumes fixed unpadded length) | `SpeechConvEncoder.downsample_mask()` computes exact valid output lengths `out_lengths` through all 3 conv+pool blocks | Ensures `TemporalContrasting` samples `t_sample` strictly within `[0, min(out_lengths) - timesteps)` so future targets never hit padded frames. |
| **Augmentations (`aug1`, `aug2`)** | `scaling(loc=2.0)` + `permutation(pat[0, warp])` + `jitter`; precomputed once in `__init__` | `SpeechContrastiveAugmenter`: fixes `pat[:, warp]` across all `80` Mel bins within `[:vlen]`, replaces `loc=2.0` scaling with mild gain/noise weak view and SpecAugment time/freq masking + segment permutation + noise strong view, keeping padding `0.0` | Fixes upstream channel-0 overwrite bug (`pat[0, warp]`) and supports stochastic per-epoch views. |
| **Dataloader Shape Handling** | `shape.index(min(shape))` heuristic | Explicit `(B, C_mel, T_frames)` from `SpeechFeatureDataset` | Prevents axis misidentification when `batch_size < 80` or `T < 80`. |
| **Pooling & Task Head** | Fixed-length flatten `Linear(features_len * C_out, num_classes)` + `CrossEntropyLoss` | `MaskedAttentionPooling(128)` ignoring padded steps + MLP regression head (`128 -> 128 -> 4`) + `MultiTargetRegressionLoss` (`smooth_l1`, `mse`, `l1`) | Handles variable-length utterances without attending to padding and predicts `[accuracy, fluency, completeness, prosodic]` continuously. |
| **TC & Projection Head Stability** | Implicit `nn.LogSoftmax()`, FP32 `torch.empty`, `BatchNorm1d` in projection head | Explicit `F.log_softmax(..., dim=-1)`, FP32 logit inner product for AMP safety, `LayerNorm` default in `projection_head` | Eliminates PyTorch deprecation warning, prevents FP16 overflow/dtype mismatches under `autocast`, and avoids `batch_size=1` BatchNorm failure. |
| **Contextual Loss (`NTXentLoss`)** | Fixed `batch_size` mask cached in `__init__` | Dynamic `_correlated_mask(zis.shape[0], device)` computed per batch in FP32 | Handles variable last batches and smoke tests safely. |
