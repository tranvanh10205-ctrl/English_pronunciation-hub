---
title: PronunAI v2.0 — English Pronunciation Assessment API
emoji: 🎙️
colorFrom: indigo
colorTo: teal
sdk: docker
app_port: 7860
pinned: false
---

# PronunAI v2.0 — FastAPI AI Inference Service

English pronunciation assessment backend powered by **Wav2Vec 2.0 + TS-TCC SSL + Rank-N-Contrast (`stage2_w2v2_tstcc_rnc_v2`)** and **VAD Chunking**.

## Endpoints
- `GET /api/health` — Live model & production limits health check.
- `POST /api/predict` — Multi-target pronunciation scoring (`Accuracy`, `Fluency`, `Completeness`, `Prosodic`), CTC word alignment, Audio Quality Gate, and automatic VAD chunking for long IELTS Part 2 recordings (`> 10s`).
- `POST /api/predict-session` — Multi-utterance speaker profile aggregation.

## Required Space Secrets (Settings -> Variables and secrets)
- `REQUIRE_AUTH=1`
- `AI_API_SECRET=<same random secret set in Vercel>`
- `SUPABASE_JWKS_URL=https://qleqrdktmippjnkpivrh.supabase.co/auth/v1/.well-known/jwks.json`
- `ALLOWED_ORIGINS=https://<your-vercel-domain>.vercel.app`
