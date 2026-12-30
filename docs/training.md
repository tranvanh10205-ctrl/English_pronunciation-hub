# Training Pipeline & Phase 5 Results

Implemented in `src/pronunciation/training/trainer.py` and `scripts/train.py`, using `configs/training.yaml` and `configs/model.yaml`.

## Discipline & Configuration
- **GPU:** NVIDIA GeForce RTX 4050 Laptop GPU (`CUDA 12.8`), `batch_size=32`, `grad_accum_steps=2` (effective batch size `64`), `grad_clip_norm=1.0`, `seed=42`.
- **Data isolation:** All training and model selection (`ckp_best.pt` via lowest `val_loss`, early stopping `patience=10`, `ReduceLROnPlateau`) use `train` (`2,000`) and `val` (`500`) only. The official `test` split (`2,500`) remains untouched until Phase 6.

## Phase 5 Runs (Validation Set Summary)

| Run | Mode | Best Epoch | `val_loss` | Val Macro MAE | Accuracy PCC | Fluency PCC | Completeness MAE | Prosodic PCC | Peak VRAM | Time |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `supervised_baseline` | `supervised` | 18 | 0.4971 | 0.6852 | 0.6762 | 0.7391 | 0.2039 | 0.7361 | 89.93 MB | 24.76s |
| `tstcc_pretrain` | `self_supervised` | 27 | 7.7986 | — | — | — | — | — | 129.48 MB | 572.19s |
| `tstcc_linear_probe` | `linear_probe` | 33 | 0.4824 | 0.6626 | 0.7225 | 0.7429 | 0.1253 | 0.7351 | 39.73 MB | 86.07s |
| `tstcc_finetune` | `fine_tune` | 15 | **0.4221** | **0.5865** | **0.7459** | **0.8186** | **0.0998** | **0.8160** | 89.93 MB | 63.74s |
