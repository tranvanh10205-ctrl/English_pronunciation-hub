# English Pronunciation Assessment System (SpeechOcean762 + TS-TCC)

End-to-end English pronunciation assessment system built on **SpeechOcean762** and **TS-TCC (Time-Series Representation Learning via Temporal and Contextual Contrasting)**, enhanced with **Wav2Vec2 CTC Forced Alignment** for word-level pronunciation diagnostics and completeness verification.

## Key Capabilities

- **Four Independent Assessment Criteria (`0–10`):** `Accuracy`, `Fluency`, `Completeness`, and `Prosodic / Intonation` (`total` preserved strictly as dataset metadata).
- **Methodologically Verified TS-TCC Adaptation:** Audited upstream `references/TS-TCC/upstream/` (read-only), fixed multi-channel permutation (`pat[:, warp]`), dynamic-batch `NTXentLoss`, AMP stability, and masked temporal pooling under `src/pronunciation/` (documented in [AUDIT.md](references/TS-TCC/AUDIT.md) & [ADAPTATION.md](references/TS-TCC/ADAPTATION.md)).
- **Two Practical Assessment Modes:**
  - **Guided Reading (with Reference Sentence):** Combines `stage2_w2v2_tstcc_finetune` (`Accuracy PCC=0.6751`, `Fluency PCC=0.7539`, `Prosodic PCC=0.7571`; Speaker-level `PCC = 0.8655 / 0.8958 / 0.8962`) with CTC word-level forced alignment (`Good` / `Unclear` / `Missing/Weak` badges + timestamps + WPM).
  - **Free Speech (Audio-Only):** Evaluates `Accuracy`, `Fluency`, and `Prosodic` while transparently marking `Completeness` unverified without reference text.
- **Audio Quality Gate & Multi-Sentence Session Profile:** Detects silence, clipping, short recordings, and aggregates multi-utterance practice sessions.

## Directory Structure

- `configs/` — YAML configurations (`dataset.yaml`, `preprocessing.yaml`, `model.yaml`, `training.yaml`, `evaluation.yaml`, `stage1_v2.yaml`, `stage2_w2v2.yaml`)
- `data/speechocean762/` — Raw SpeechOcean762 corpus (untouched, read-only)
- `data/{splits,metadata,processed,processed_v2,processed_stage2,cache}/` — Speaker-disjoint manifests, train-only normalization stats, and feature caches
- `references/TS-TCC/` — Unmodified `upstream/` repo + `AUDIT.md` & `ADAPTATION.md`
- `src/pronunciation/` — Core package (`data/`, `preprocessing/`, `asr/`, `models/`, `training/`, `evaluation/`, `inference/`, `utils/`)
- `scripts/` — CLI scripts (`inspect_dataset.py`, `check_env.py`, `prepare_data.py`, `prepare_data_v2.py`, `prepare_data_stage2.py`, `train.py`, `evaluate.py`, `predict.py`)
- `deployment/` — FastAPI REST backend (`deployment/api/app.py`), Streamlit web app (`deployment/frontend/app.py`), `Dockerfile`
- `experiments/` — Checkpoints, training logs, evaluation JSON/Markdown reports, and plots
- `tests/` — Automated unit, GPU smoke, and API tests
- `docs/` — Technical documentation (`dataset.md`, `preprocessing.md`, `architecture.md`, `training.md`, `evaluation.md`, `deployment.md`, `experiment_log.md`)

## Usage Commands (Windows `.venv` with CUDA RTX 4050)

```powershell
# 1. Verify CUDA environment & run test suite
.venv\Scripts\python.exe scripts\check_env.py
.venv\Scripts\python.exe -m pytest -v tests\test_inference_and_api.py

# 2. Data inspection & preprocessing
.venv\Scripts\python.exe scripts\inspect_dataset.py
.venv\Scripts\python.exe scripts\prepare_data.py
.venv\Scripts\python.exe scripts\prepare_data_stage2.py

# 3. Train & evaluate models
.venv\Scripts\python.exe scripts\train.py --mode self_supervised --arch w2v2_fusion --override-config configs\stage2_w2v2.yaml --run-name stage2_w2v2_tstcc_pretrain
.venv\Scripts\python.exe scripts\train.py --mode fine_tune --arch w2v2_fusion --override-config configs\stage2_w2v2.yaml --run-name stage2_w2v2_tstcc_finetune --pretrained-ckpt experiments\checkpoints\stage2_w2v2_tstcc_pretrain\ckp_best.pt
.venv\Scripts\python.exe scripts\evaluate_stage2.py

# 4. Run CLI inference on a WAV file
.venv\Scripts\python.exe scripts\predict.py --audio path\to\sample.wav --reference-text "WE CALL IT BEAR"

# 5. Launch FastAPI backend & Streamlit web UI
.venv\Scripts\python.exe -m uvicorn deployment.api.app:app --host 127.0.0.1 --port 8000
.venv\Scripts\python.exe -m streamlit run deployment\frontend\app.py
```
