# Architectural & Engineering Decisions

## ADR-001: Preserve Raw SpeechOcean762 Read-Only and Use Speaker-Disjoint Splits
- **Date:** 2026-12-18 (Phase 0 / Phase 1)
- **Context:** `data/speechocean762/` contains 2,500 train (125 speakers) and 2,500 test (125 speakers) utterances with zero speaker overlap, plus auxiliary CSVs (`metadata_check.csv`, `metadata_split.csv`) containing legacy absolute paths.
- **Decision:** Never modify or move `data/speechocean762/`. Build reproducible speaker-disjoint `train`/`val` manifests from official `train/` only, keep `test/` strictly untouched until final evaluation, and store processed features/caches under `data/processed/`, `data/splits/`, `data/metadata/`, and `data/cache/`.

## ADR-002: Treat the Four Pronunciation Targets Independently and Preserve `total` as Metadata
- **Date:** 2026-12-18 (Phase 0)
- **Context:** Inspection of `scores.json` showed `total` equals the arithmetic mean of `[accuracy, fluency, completeness, prosodic]` in only `2.72%` (`136/5000`) of samples (`MAE = 1.0032`), and `completeness` is `10.0` in `99.5%` (`4975/5000`) of samples.
- **Decision:** Train a 4-output regression head for `accuracy`, `fluency`, `completeness`, and `prosodic`, report per-target metrics independently with constant-target guards, and retain `total` strictly as metadata.

## ADR-003: Preserve TS-TCC Core Objectives While Fixing Upstream Multi-Channel & Speech Bugs
- **Date:** 2026-12-18 (Phase 2)
- **Context:** Upstream `references/TS-TCC/upstream/` (`15bdfd6eced6aeb6c638839828effe1b4b2ea391`) contains `pat[0, warp]` single-channel overwrite in `permutation()`, `loc=2.0` scaling, fixed-length flatten head, static `NTXentLoss` batch mask, and classification-only `CrossEntropyLoss`.
- **Decision:** Keep `references/TS-TCC/upstream/` completely unmodified. Implement speech-adapted TS-TCC under `src/pronunciation/` preserving dual-view Temporal Contrasting (`Seq_Transformer` + cross-view InfoNCE) and Contextual Contrasting (`projection_head` + `NTXentLoss`), while fixing multi-channel augmentation, masked temporal pooling, dynamic batch masking, AMP safety, and 4-target regression.

## ADR-004: Isolate CUDA PyTorch Environment in `.venv` for RTX 4050
- **Date:** 2026-12-18 (Phase 1)
- **Context:** System Python `3.13.9` had `torch 2.12.0+cpu` and mismatched `torchaudio 2.11.0+cu128` (`libtorchaudio.pyd` load failure), leaving CUDA unavailable despite an RTX 4050 Laptop GPU (`6141 MiB` VRAM).
- **Decision:** Create a project `.venv` with matching CUDA-enabled `torch` and `torchaudio` and enforce `require_cuda: true` when `device: cuda` is configured (no silent CPU fallback).

## ADR-005: Expose Both `tstcc_finetune_mse` and `cnn_bigru_baseline` Based on Phase 7 Evidence
- **Date:** 2026-12-19 (Phase 7)
- **Context:** Controlled ablations showed TS-TCC SSL pretraining + MSE fine-tuning (`tstcc_finetune_mse`) strongly improves over plain CNN (`0.5910/0.6725/0.6489` vs `0.4604/0.5582/0.5421` PCC), while adding sequential BiGRU layers (`cnn_bigru_baseline`) yields the strongest overall test accuracy/fluency/prosodic correlation (`0.5966/0.7207/0.6963` PCC).
- **Decision:** Support selectable checkpoints (`tstcc_finetune_mse` as the primary TS-TCC model and `cnn_bigru_baseline` as the strongest supervised sequence baseline) in Phase 8 inference/deployment without distorting experimental claims.
