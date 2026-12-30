---
title: PronunAI v2.0 — English Pronunciation Assessment API
emoji: 🎙️
colorFrom: indigo
colorTo: blue
sdk: gradio
sdk_version: 5.25.0
python_version: "3.11"
app_file: app.py
pinned: false
---

# PronunAI v2.0 — Free CPU FastAPI + Gradio AI Service

100% Free Hugging Face Space (**Gradio SDK + CPU basic 16 GB RAM**) hosting the **FastAPI** pronunciation assessment backend powered by **Wav2Vec 2.0 + TS-TCC SSL + Rank-N-Contrast (`stage2_w2v2_tstcc_rnc_v2`)** and **VAD Chunking**.

## API Endpoints (called by Vercel Next.js BFF)
- `GET /api/health` — Live health & model status.
- `POST /api/predict` — 4-target scoring (`Accuracy`, `Fluency`, `Completeness`, `Prosodic`), CTC word alignment, Audio Quality Gate, and VAD chunking (`> 10s`).
- `POST /api/predict-session` — Multi-utterance speaker profile aggregation.
- `GET /gradio` — Built-in quick test UI.

## Space Variables & Secrets (Settings -> Variables and secrets)
- Secret `AI_API_SECRET` = `<same secret set in Vercel>`
- Variable `REQUIRE_AUTH` = `1`
- Variable `SUPABASE_JWKS_URL` = `https://qleqrdktmippjnkpivrh.supabase.co/auth/v1/.well-known/jwks.json`
