# Official TS-TCC Upstream Audit (`references/TS-TCC/upstream/`)

- **Upstream Repository Commit:** `15bdfd6eced6aeb6c638839828effe1b4b2ea391` (see `COMMIT.txt`)
- **Upstream Files Policy:** Read-only reference. Zero edits inside `references/TS-TCC/upstream/`.

---

## 1. Module Inventory & Architecture Breakdown

| File | Symbol(s) | Responsibility in Upstream |
| --- | --- | --- |
| `main.py` | CLI + orchestration | Parses args, dynamically loads `config_files/{selected_dataset}_Configs.py` via `exec()`, runs `Trainer` and `model_evaluate()`, writes metrics via `_calc_metrics()`. |
| `models/model.py` | `base_Model` | 3-block 1D-CNN encoder (`Conv1d -> BatchNorm1d -> ReLU -> MaxPool1d`) + flattening linear classifier `self.logits`. Returns `(logits, x)` where `x` has shape `(B, final_out_channels, T')`. |
| `models/attention.py` | `Seq_Transformer`, `Transformer`, `Attention`, `FeedForward`, `PreNorm`, `Residual` | Patch linear projection (`patch_size -> dim`), prepends learnable CLS-like token `c_token`, runs `depth=4, heads=4, mlp_dim=64` PreNorm Transformer, returns `c_t = x[:, 0]`. |
| `models/TC.py` | `TC` | Temporal Contrasting module: transposes `(B, C, T') -> (B, T', C)`, samples a single random cut `t_samples in [0, seq_len - timesteps)`, encodes `z_aug1[:, :t_samples+1, :]` via `Seq_Transformer` into `c_t`, predicts `timesteps` future steps of `z_aug2` via `Wk[i](c_t)`, computes cross-batch InfoNCE loss `nce`, and projects `c_t` through `projection_head` to `(B, final_out_channels // 4)`. |
| `models/loss.py` | `NTXentLoss` | Contextual Contrasting loss across `(zis, zjs)` (`2N` views) using cosine or dot similarity, temperature `0.2`, masking self and positive pairs. |
| `dataloader/augmentations.py` | `DataTransform`, `scaling`, `jitter`, `permutation` | Generates weak view (`scaling`) and strong view (`permutation` + `jitter`). |
| `dataloader/dataloader.py` | `Load_Dataset`, `data_generator` | Loads `train.pt`, `val.pt`, `test.pt`, enforces `(N, C, T)` shape, precomputes `aug1, aug2` once inside `__init__` for `self_supervised` mode. |
| `trainer/trainer.py` | `Trainer`, `model_train`, `model_evaluate` | Runs `num_epoch` epochs with `CrossEntropyLoss` (for supervised/fine-tune/linear/random_init) or `loss = (tc1 + tc2)*1.0 + ntxent(zis, zjs)*0.7` (for `self_supervised`). Saves only `ckp_last.pt`. |
| `utils.py` | `_calc_metrics`, `set_requires_grad`, `fix_randomness`, `_logger`, `copy_Files` | Computes `classification_report`, `cohen_kappa_score`, `accuracy_score`, `confusion_matrix`; exports `.xlsx` and `.torch`. |

---

## 2. Upstream Config Summary

| Dataset Config | `input_channels` | `kernel_size` | `stride` | `final_out_channels` | `features_len` | `num_classes` | `batch_size` | `TC.hidden_dim` | `TC.timesteps` |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `HAR_Configs.py` | 9 | 8 | 1 | 128 | 18 | 6 | 128 | 100 | 6 |
| `Epilepsy_Configs.py` | 1 | 8 | 1 | 128 | 24 | 2 | 128 | 100 | 10 |
| `sleepEDF_Configs.py` | 1 | 25 | 3 | 128 | 127 | 5 | 128 | 64 | 50 |
| `pFD_Configs.py` | 1 | 32 | 4 | 128 | 162 | 3 | 64 | 64 | 50 |

Common settings across configs: `dropout = 0.35`, `num_epoch = 40`, `lr = 3e-4`, `Adam(betas=(0.9, 0.99), weight_decay=3e-4)`, `drop_last = True`, `Context_Cont.temperature = 0.2`, `use_cosine_similarity = True`, `lambda1 = 1.0`, `lambda2 = 0.7` (hardcoded in `trainer/trainer.py`).

---

## 3. Dependency Audit (AST Scan vs Upstream `README.md`)

- **Core imports used by `main.py`, `models/`, `trainer/`, `dataloader/`, `utils.py`:**
  - `torch` (upstream tested on `1.7`; workspace currently has `2.12.0+cpu` with broken `torchaudio` — must fix in Phase 1 `.venv` with CUDA)
  - `numpy` (installed: `2.4.2`)
  - `einops` (required by `models/attention.py`, **missing from upstream `README.md` requirements**; installed: `0.8.2`)
  - `pandas` (installed: `3.0.0`)
  - `scikit-learn` (installed: `1.8.0`)
- **Upstream-only / non-core dependencies:**
  - `openpyxl`: only needed if exporting `.xlsx` in upstream `utils.py` (`et_xmlfile`/`openpyxl 3.1.5` installed, though our regression pipeline will use JSON/CSV).
  - `mne=='0.20.7'`: Sleep-EDF preprocessing only (not needed for SpeechOcean762).
  - `mat4py`: Fault Diagnosis preprocessing only (not needed for SpeechOcean762).
- **Python 3.13 note:** `data_preprocessing/sleep-edf/dhedfreader.py` emits `SyntaxWarning` on unescaped regex strings; core `models/`, `trainer/`, `dataloader/` import cleanly without syntax errors.

---

## 4. Critical Bugs & Speech-Incompatibilities Discovered in Upstream

1. **`dataloader/augmentations.py:43` multi-channel bug in `permutation()`:**
   - Upstream executes `ret[i] = pat[0, warp]`, copying channel `0` across all `C` channels and discarding channels `1..C-1`.
   - For multi-channel acoustic features (e.g., 80-bin log-Mel spectrograms), this destroys spectral information. Must fix in `src/pronunciation/` to `pat[:, warp]` and pair with speech-appropriate augmentations.
2. **`dataloader/augmentations.py:20` scaling mean (`loc=2.`):**
   - `scaling()` multiplies raw amplitudes by `N(2.0, sigma)`, which distorts standardized log-Mel dB magnitudes; weak augmentation for speech needs calibrated gain/SpecAugment/time-jitter parameters.
3. **`dataloader/dataloader.py:21` unsafe channel axis heuristic:**
   - Uses `X_train.shape.index(min(X_train.shape)) != 1` to guess the channel axis. When `C=80` (Mel bins) and `N < 80` (smoke tests) or `T < 80`, this misidentifies batch or time as channel. Must enforce explicit `(B, C, T)` shape.
4. **`dataloader/dataloader.py:32-33` static one-time augmentation:**
   - Precomputes `aug1, aug2` once in `Dataset.__init__` across all epochs, preventing stochastic per-epoch views during SSL pretraining.
5. **`models/loss.py` fixed `batch_size` mask & per-batch reinstantiation:**
   - `NTXentLoss` caches a `(2*batch_size, 2*batch_size)` mask at init, and `trainer.py:83` reinstantiates `NTXentLoss` every batch. Crashes if a batch has fewer than `config.batch_size` samples (e.g. `val` or small batches).
6. **`models/TC.py` AMP, deprecation, and sequence-length constraints:**
   - `nn.LogSoftmax()` lacks `dim=-1` / `dim=1`.
   - `torch.empty(...).float().to(self.device)` forces FP32 allocation, risking dtype mismatch under `torch.cuda.amp.autocast`.
   - `projection_head` uses `BatchNorm1d`, which fails when `batch_size == 1`.
   - Requires `seq_len > self.timestep` (if `T'` after 3 downsampling conv/pool blocks is too short, `torch.randint(seq_len - self.timestep, ...)` raises `RuntimeError`).
7. **`models/model.py` fixed-length flatten head & classification-only training:**
   - `self.logits = nn.Linear(configs.features_len * configs.final_out_channels, configs.num_classes)` assumes fixed-length inputs and single-label classification (`CrossEntropyLoss`, `.long()` labels, `argmax`).
   - SpeechOcean762 utterances range from `1.59s` to `20.41s` (`p95 = 7.43s`, `p99 = 11.07s`) and require **4-target continuous regression** (`accuracy`, `fluency`, `completeness`, `prosodic`) with attention/masked temporal pooling or calibrated fixed framing while keeping `(B, final_out_channels, T')` intact for `TC`.
8. **`trainer/trainer.py` checkpointing & data leakage discipline:**
   - Saves only `ckp_last.pt` (no best-validation checkpointing) and calls `model_evaluate(..., test_dl)` inside `Trainer()`. Must keep `test` strictly isolated until final evaluation.
9. **`main.py` dynamic `exec()` and non-deterministic cuDNN flags:**
   - Uses `exec(f'from config_files.{data_type}_Configs ...')` and sets `torch.backends.cudnn.deterministic = False`. Replaced by YAML/dataclass configs in `src/pronunciation/`.
