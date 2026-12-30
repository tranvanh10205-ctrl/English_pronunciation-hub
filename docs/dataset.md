# Dataset Specification: SpeechOcean762

Full inspection data and plots live in [dataset_report.md](../experiments/results/dataset_report/dataset_report.md) and [summary.json](../experiments/results/dataset_report/summary.json).

## Verified Corpus Facts (Phase 0)

- **Official splits:** `train` (`2,500` utterances, `125` speakers) and `test` (`2,500` utterances, `125` speakers) with `0` speaker overlap and `0` utterance overlap.
- **Audio:** `16,000 Hz`, mono (`1` channel), `PCM_16` WAV (`0` missing, `0` corrupted, `0` zero-frame, `0` duplicate MD5 hashes among the `5,000` referenced utterances; `245` extra unreferenced `.WAV` files exist under `WAVE/`).
- **Durations:** `1.59s` min, `3.53s` median, `4.01s` mean, `7.43s` p95, `11.07s` p99, `20.41s` max (`5.567` hours total).
- **Sentence-level targets (`resource/scores.json`):**
  - Primary targets (`[0, 10]`): `accuracy`, `fluency`, `completeness`, `prosodic`
  - Metadata target (`[0, 10]`): `total` (matches arithmetic mean of the 4 targets in only `2.72%` of samples)
  - Critical skew: `completeness == 10.0` in `4,975 / 5,000` (`99.5%`) utterances (`scores.json` scales completeness to `[0, 10]`, whereas `scores-detail.json` stores `[0, 1]`).

## Data Integrity Rules

- Never modify `data/speechocean762/`.
- Construct any validation partition strictly speaker-disjoint from `train/` (`0` overlap with `train` and `test`).
- Fit normalization statistics on `train` split only.
