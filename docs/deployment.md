# Inference & Deployment Guide (Phase 8 / Stage 3)

## 1. End-to-End Inference Pipeline (`src/pronunciation/inference/`)

`PronunciationPredictor` executes the exact verified training preprocessing and model inference pipeline:
1. **Audio Loading & Quality Gate (`quality.py`):** Decodes WAV via `soundfile`, resamples to `16 kHz` mono if needed, checks duration, microphone clipping (`>= 0.999`), near-silence, active speech ratio, and internal pauses (`>= 200 ms`).
2. **Feature Extraction & Alignment (`predictor.py`):**
   - **Stage 2 Default (`stage2_w2v2_tstcc_finetune`):** Runs `Wav2Vec2Aligner` (`WAV2VEC2_ASR_BASE_960H` from `data/cache/torch_hub`) in a single GPU pass to extract `768`-d embeddings (`50 Hz`, standardized with `stage2_w2v_norm_stats.json`), decodes greedy `asr_transcript`, and when `reference_text` is provided, performs CTC forced alignment (`12`-d standardized stats + per-word confidence & timestamps).
   - **Acoustic-Only Checkpoints (`stage1_supervised_bigru_cccmse`, `tstcc_finetune_mse`, etc.):** Extracts `163`-ch or `80`-ch log-Mel features and normalizes with `train`-fitted statistics.
3. **Structured Output & Rubric (`rubric.py`):**
   - Four independent scores (`accuracy`, `fluency`, `completeness`, `prosodic` in `[0, 10]`).
   - Clear distinction between `reference_text` (`user` / `dataset`) and `asr_transcript` (auto-decoded).
   - Marks `completeness.reliable = False` when no `reference_text` is supplied (Free Speech mode), and calibrates `completeness` with word-level CTC presence/coverage in Guided Reading mode.
   - Supports multi-sentence aggregation (`aggregate_session_results`) for high-reliability speaker profiles (`test` speaker-level Pearson `r = 0.866–0.902`).

---

## 2. CLI Usage (`scripts/predict.py`)

```powershell
# Guided Reading (with target reference sentence)
.venv\Scripts\python.exe scripts\predict.py --audio path\to\recording.wav --reference-text "WE CALL IT BEAR"

# Free Speech (audio-only, no reference sentence)
.venv\Scripts\python.exe scripts\predict.py --audio path\to\recording.wav

# Multi-Sentence Session Profile
.venv\Scripts\python.exe scripts\predict.py --audio utt1.wav utt2.wav --reference-text "SENTENCE ONE" "SENTENCE TWO"
```

---

## 3. FastAPI REST Backend (`deployment/api/app.py`)

Start the API server locally on RTX 4050 GPU:

```powershell
.venv\Scripts\python.exe -m uvicorn deployment.api.app:app --host 127.0.0.1 --port 8000
```

Endpoints:
- `GET /api/health` — Returns GPU device status, default model run, and available checkpoints.
- `POST /api/predict` — Multipart form (`file`, optional `reference_text`, optional `model_run`).
- `POST /api/predict-session` — Multipart form (`files`, optional `reference_texts`, optional `model_run`).

---

## 4. Streamlit Web Frontend (`deployment/frontend/app.py`)

Start the interactive web application:

```powershell
.venv\Scripts\python.exe -m streamlit run deployment\frontend\app.py
```

Features:
- WAV upload or direct browser microphone recording (`st.audio_input`) + playback.
- Optional target reference sentence (switches between Guided Reading and Free Speech).
- Four assessment cards, horizontal score bar chart, Audio Quality Gate alerts, color-coded word-by-word pronunciation badges (`Good` / `Unclear` / `Missing/Weak`), and a Multi-Sentence Session Profile tab.
