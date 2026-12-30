# Architecture Overview

This project adapts **TS-TCC (Time-Series Representation Learning via Temporal and Contextual Contrasting)** to multi-output speech pronunciation assessment on SpeechOcean762.

- **Upstream reference (read-only):** `references/TS-TCC/upstream/` (commit `15bdfd6eced6aeb6c638839828effe1b4b2ea391`)
- **Upstream audit:** [references/TS-TCC/AUDIT.md](../references/TS-TCC/AUDIT.md)
- **Adaptation specification:** [references/TS-TCC/ADAPTATION.md](../references/TS-TCC/ADAPTATION.md)

## Pipeline Architecture

1. **Acoustic Front-end (`configs/preprocessing.yaml`):** `16 kHz` mono PCM -> waveform peak normalization -> `80`-bin log-Mel spectrogram (`25 ms` window, `10 ms` hop) -> padding/truncation to `800` frames + boolean valid mask -> `train`-only channel z-score standardization.
2. **Backbone Encoder (`configs/model.yaml`):** 3-stage 1D-CNN encoder outputting `(B, 128, T')` temporal representations.
3. **Self-Supervised Pretraining (TS-TCC):**
   - Speech-safe weak/strong views (`aug1`, `aug2`) fixing upstream `pat[0, warp]` single-channel overwrite.
   - `TemporalContrasting`: causal `Seq_Transformer` predicting future latent steps across views (`lambda_tc = 1.0`).
   - `ContextualContrasting`: projection head + dynamic-batch `NTXentLoss` (`lambda_cc = 0.7`, `temperature = 0.2`).
4. **Supervised Fine-Tuning / Multi-Output Regression:**
   - Masked attention temporal pooling over `(B, 128, T')` -> 4-output regression head predicting `[accuracy, fluency, completeness, prosodic]`.
