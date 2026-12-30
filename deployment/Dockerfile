# Production GPU/Universal Dockerfile for English Pronunciation Assessment API v2.0
FROM pytorch/pytorch:2.6.0-cuda12.4-cudnn9-runtime

WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends libsndfile1 && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml requirements.txt README.md source.html ./
COPY src ./src
RUN pip install --no-cache-dir -e ".[deploy]"

COPY configs ./configs
COPY scripts ./scripts
COPY deployment ./deployment
COPY data/metadata ./data/metadata
COPY experiments/checkpoints/stage2_w2v2_tstcc_rnc_v2/ckp_best.pt ./experiments/checkpoints/stage2_w2v2_tstcc_rnc_v2/ckp_best.pt
COPY experiments/checkpoints/stage2_w2v2_tstcc_rnc_v2/run_config.json ./experiments/checkpoints/stage2_w2v2_tstcc_rnc_v2/run_config.json
COPY experiments/checkpoints/stage1_supervised_bigru_cccmse/ckp_best.pt ./experiments/checkpoints/stage1_supervised_bigru_cccmse/ckp_best.pt
COPY experiments/checkpoints/stage1_supervised_bigru_cccmse/run_config.json ./experiments/checkpoints/stage1_supervised_bigru_cccmse/run_config.json

# Pre-bake Wav2Vec 2.0 ASR Base weights so first request has zero download latency
RUN mkdir -p /app/data/cache/torch_hub && \
    python -c "import torch, torchaudio; torch.hub.set_dir('/app/data/cache/torch_hub'); torchaudio.pipelines.WAV2VEC2_ASR_BASE_960H.get_model()"

ENV DEVICE=cuda
ENV ALLOW_CPU=1
ENV PRONUNCIATION_MODEL_RUN=stage2_w2v2_tstcc_rnc_v2
ENV FALLBACK_MODEL_RUN=stage1_supervised_bigru_cccmse
ENV MAX_CONCURRENT_INFERENCE=2
ENV MAX_UPLOAD_MB=10
ENV MAX_AUDIO_DURATION_SEC=120
ENV RATE_LIMIT_PER_MIN=20
ENV ENABLE_VAD_CHUNKING=1
ENV VAD_MAX_CHUNK_SEC=10.0

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=25s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/health', timeout=4)" || exit 1

CMD ["uvicorn", "deployment.api.app:app", "--host", "0.0.0.0", "--port", "8000"]
