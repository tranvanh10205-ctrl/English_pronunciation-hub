# Audio Preprocessing Pipeline

Implemented in `src/pronunciation/preprocessing/` and `src/pronunciation/data/`, driven by `configs/dataset.yaml` and `configs/preprocessing.yaml` via `scripts/prepare_data.py`.

## Pipeline Steps

1. **Speaker-Disjoint Split Generation (`src/pronunciation/data/splits.py`):**
   - Reads official `train/` and `test/` Kaldi metadata and `resource/scores.json` (read-only).
   - Splits the 125 `train` speakers deterministically (`seed=42`, stratified by child/adult age, gender, and `completeness < 10`) into `train` (`100` speakers / `2,000` utterances) and `val` (`25` speakers / `500` utterances).
   - Preserves official `test` (`125` speakers / `2,500` utterances) completely untouched (`0` speaker overlap across `train`, `val`, `test`).
2. **Audio Validation & Normalization (`src/pronunciation/preprocessing/audio.py`):**
   - Loads WAV via `soundfile`, checks non-empty & finite samples, converts to mono, resamples if `orig_sr != 16000`, and applies peak normalization (with `peak <= 1e-8` zero-division guard).
3. **Log-Mel Extraction & Framing (`src/pronunciation/preprocessing/features.py`):**
   - `80`-bin log-Mel spectrogram (`sample_rate=16000`, `n_fft=400`, `win_length=400`, `hop_length=160`, `f_min=0`, `f_max=8000`, `log_eps=1e-6`).
   - Pads or truncates to `max_frames=800` (`8.0s`, covering `96.34%` of utterances without truncation) and tracks `valid_lengths`.
4. **Train-Only Standardization (`ChannelStandardizer`):**
   - Computes per-frequency-bin mean and std strictly across valid frames of `train` only (`float64` accumulators), saves to `data/metadata/feature_norm_stats.json`, transforms `train`/`val`/`test`, and enforces exact `0.0` in padded regions.

## Verification Report

See [experiments/results/preprocessing_report.json](../experiments/results/preprocessing_report.json):
- `train` valid-frame mean abs max = `0.0`, std = `1.0`..`1.0`, pad max abs = `0.0`, finite = `true`.
- `val` / `test` finite = `true`, pad max abs = `0.0`.
