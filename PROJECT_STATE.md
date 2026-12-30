# PROJECT_STATE

Last updated: 2026-12-30

## Current Phase
- **v1.0 COMPLETED (Phases 0–8 + Improvement Stages 1–3):**
  - Phase 0 — Environment and Dataset Inspection
  - Phase 1 — Project Structure, Documentation, and CUDA Environment Initialization
  - Phase 2 — Official TS-TCC Repository and Dependency Audit
  - Phase 3 — Audio Preprocessing Pipeline and Validation
  - Phase 4 — TS-TCC Speech Adaptation and GPU Forward/Backward Smoke Tests
  - Phase 5 — Train Supervised Baseline and TS-TCC Models
  - Phase 6 — Independent Evaluation of the Four Targets on Official Test Set
  - Phase 7 — Baseline Comparisons and Controlled Ablation Studies
  - Improvement Stage 1 (Chặng 1) — Vectorized TS-TCC Augmentations, `163`-ch Enriched Acoustic Features (`1000` frames), `TS-TCC + Residual BiGRU`, `ccc_mse` Loss
  - Improvement Stage 2 (Chặng 2) — Wav2Vec2 (`WAV2VEC2_ASR_BASE_960H`) `768`-d Speech Representations + CTC Forced Alignment + `TS-TCC SSL` + `BiGRU` Fusion
  - Phase 8 / Improvement Stage 3 (Chặng 3) — End-to-End Inference Engine (`PronunciationPredictor`), Audio Quality Gate, Word-Level CTC Completeness Calibration, Multi-Sentence Session Profile, `scripts/predict.py` CLI, FastAPI Backend (`deployment/api/app.py`), Streamlit Web Frontend (`deployment/frontend/app.py`), `Dockerfile`, and End-to-End Tests (`tests/test_inference_and_api.py`).
- **v2.0 IN PROGRESS (per `plan.md`):**
  - **v2.0 Phase 1 (COMPLETED — Local Implementation):** Security & env configs (`.gitignore`, `.env.example`, local gitignored `.env` linked to Supabase Cloud `qleqrdktmippjnkpivrh`), Supabase SQL schema + RLS + triggers + private `recordings` Storage bucket (`supabase/migrations/0001_initial_schema.sql`), 77 seeded IELTS Speaking prompts across 10 topics (`supabase/migrations/0002_seed_prompts.sql`, `scripts/generate_prompt_seed.py`), setup guide (`docs/supabase_setup.md`), and production FastAPI backend (`deployment/api/security.py`, `deployment/api/app.py` v2.0.0, `src/pronunciation/inference/chunking.py`, `deployment/Dockerfile`) with Auth (`X-API-Key` / Supabase JWKS JWT), `asyncio.Semaphore(2)` concurrency cap, `<= 10 MB` upload guard, sliding-window rate limiting, and VAD chunking for long IELTS Part 2 recordings (`> 10s`).
  - **v2.0 Phase 3 (COMPLETED — CI/CD & Model Quality Gate):** `.github/workflows/ci.yml`, `.github/workflows/deploy.yml`, `scripts/verify_model_gate.py` (`6/6` passed on `stage2_w2v2_tstcc_finetune`), and automated test suite `tests/test_production_api_and_chunking.py` (`9 passed`, exit code `0`).
  - **v2.0 Phase 2 (COMPLETED — Local Build Verified, Ready for Vercel Deploy):** Built full Next.js `15.5.31` App Router + TypeScript + Tailwind CSS v4 frontend in `web/` (`@supabase/ssr` Auth + Middleware, secure server-side BFF `/api/assess` & `/api/health`, Web Audio 16 kHz Mono PCM_16 WAV recorder, TTS Shadowing, Speaking Studio for 77 Supabase prompts, Weak Words spaced mastery deck, Personal Progress Dashboard with Signed URL audio playback & `consent_ssl_training`, and Teacher Portal with class filters & inline `teacher_note`). Verified `npx tsc --noEmit`, `npm run lint`, and `npm run build` (`0` errors, exit code `0`).
  - **v2.0 Phase 4 (COMPLETED — SOTA Contrastive Learning v2 Verified on GPU):** Implemented `RankNContrastLoss` (AMP-safe `float32`), `CompletenessHardNegativeLoss`, `PronunciationPreservingAugmenter` (mic EQ tilt + bounded `<=15%` time mask + same-speaker hard negatives), Vietnamese L1 corpus pipeline (`src/pronunciation/data/vietnamese_corpus.py`, `scripts/prepare_vietnamese_data.py` with Quality Gate & `assert_speaker_disjoint`), `SyntheticIncompleteFeatureDataset`, differential-LR Domain Adaptation + replay, and end-to-end training/benchmark (`configs/phase4_rnc_v2.yaml`, `scripts/train_phase4_v2.py`, `tests/test_phase4_contrastive_v2.py`). Trained `stage2_w2v2_tstcc_ssl_v2` (15 epochs, `val_loss=4.2608`) and `stage2_w2v2_tstcc_rnc_v2` (best epoch 13) on RTX 4050 GPU — achieving new project SOTA on official unseen Test (`N=2,500`, `125` speakers): Utterance PCC `0.6922 / 0.7653 / 0.7613` (CCC `0.6697 / 0.7437 / 0.7401`), Speaker PCC `0.8755 / 0.9047 / 0.9013` (CCC `0.8590 / 0.8808 / 0.8760`), Completeness Separation Gap `4.1436` (`9.8295` full vs `5.6859` incomplete), and `7/7 PASS` on Model Quality Gate.
  - **v2.0 Deployment Packaging (COMPLETED):** Switched default production model to Phase 4 SOTA (`stage2_w2v2_tstcc_rnc_v2`) across FastAPI, Dockerfiles, and Next.js `web/`; opened selective `.gitignore` exceptions for the two lightweight production checkpoints (`4.90 MB` + `3.08 MB`) and `data/metadata/*.json` (`40 KB`); built `deployment/Dockerfile.hf` (non-root uid `1000`, port `7860`, CPU PyTorch, pre-baked Wav2Vec 2.0), `deployment/hf_space/README.md`, `scripts/deploy_hf_space.py` (`87 files, 8.50 MB` dry-run verified), updated `.github/workflows/deploy.yml` with `deploy-hf-space` & `7/7` Phase 4 Model Quality Gate, wrote `docs/deploy_v2_checklist.md`, and initialized clean Git `main` linked to `https://github.com/tranvanh10205-ctrl/English_pronunciation-hub.git`.
  - **v2.0 Living Documentation:** Updated `nhat_ky_trien_khai_v2.docx` via `scripts/build_v2_progress_doc.py` with full step-by-step ideas, core code snippets, v1.0 vs v2.0 benchmark tables, embedded Phase 4 test scatter plot, and deployment packaging guide.

## Production / Default Model Summary
- **Primary Default Checkpoint:** `stage2_w2v2_tstcc_finetune` (`experiments/checkpoints/stage2_w2v2_tstcc_finetune/ckp_best.pt`)
  - Official Unseen Test Set (`N = 2,500`, `125` speakers):
    - Utterance-level: `Accuracy` (`MAE=0.8397, PCC=0.6751, CCC=0.6399`), `Fluency` (`MAE=0.6816, PCC=0.7539, CCC=0.7267`), `Prosodic` (`MAE=0.6814, PCC=0.7571, CCC=0.7246`).
    - Speaker-level (`125` speakers): `Accuracy PCC=0.8655`, `Fluency PCC=0.8958`, `Prosodic PCC=0.8962` (`Macro MAE=0.3475`).
  - Guided Reading Completeness: Calibrated with CTC forced alignment word-presence & LCS word coverage (`test_inference_and_api.py` verified `> 2.0` point separation between complete and incomplete test recordings, plus color-coded word-by-word diagnostics).
- **Audio-Only Alternative Checkpoint:** `stage1_supervised_bigru_cccmse` (`Accuracy PCC=0.6243`, `Fluency PCC=0.7257`, `Prosodic PCC=0.7003`; Speaker `PCC = 0.8196 / 0.8637 / 0.8375`).

## Artifacts Created in Phase 8 / Stage 3
- `src/pronunciation/inference/{__init__,quality,rubric,predictor}.py`
- `scripts/predict.py`
- `deployment/{__init__,Dockerfile}`, `deployment/api/{__init__,app}.py`, `deployment/frontend/app.py`, `source.html` (integrated Speaking Practice Hub + FastAPI Pronunciation Assessment UI served at `/`)
- `tests/test_inference_and_api.py` (`3 passed`, exit code `0`)
- `docs/{deployment,experiment_log}.md`, updated `README.md`, `PROJECT_STATE.md`, `EXPERIMENT_LOG.md`

## Next Optional Extensions
- Collect/pretrain TS-TCC SSL on unlabeled Vietnamese-accented English recordings to further reduce L1 domain shift for Vietnamese learners.
- Add phoneme-level International Phonetic Alphabet (IPA) feedback using SpeechOcean762 `resource/lexicon.txt` and `scores.json` word/phoneme annotations.
