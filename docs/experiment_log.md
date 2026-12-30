# Experiment Summary & Progression Log

Canonical per-run records are maintained in [EXPERIMENT_LOG.md](../EXPERIMENT_LOG.md).

## Progression Across Official Test Set (`N = 2,500`, `125` Unseen Speakers)

| Milestone | Representative Run | Macro MAE | Acc MAE / PCC | Flu MAE / PCC | Pro MAE / PCC | Spk PCC (Acc / Flu / Pro) |
| --- | --- | ---: | --- | --- | --- | --- |
| Phase 5/6 Baseline | `supervised_baseline` (80-ch CNN) | `0.7405` | `0.9709 / 0.4604` | `0.8907 / 0.5582` | `0.8951 / 0.5421` | `0.6607 / 0.7205 / 0.6923` |
| Phase 5/6 TS-TCC | `tstcc_finetune` (SmoothL1) | `0.6625` | `0.9057 / 0.5696` | `0.8015 / 0.6453` | `0.8246 / 0.6328` | `0.7583 / 0.7822 / 0.7667` |
| Phase 7 TS-TCC + MSE | `tstcc_finetune_mse` | `0.6539` | `0.8948 / 0.5910` | `0.7673 / 0.6725` | `0.8017 / 0.6489` | `0.7780 / 0.8059 / 0.7749` |
| Phase 7 Sequence Baseline | `cnn_bigru_baseline` | `0.6147` | `0.8765 / 0.5966` | `0.7288 / 0.7207` | `0.7643 / 0.6963` | `0.7864 / 0.8584 / 0.8331` |
| Stage 1 Enriched Acoustic | `stage1_supervised_bigru_cccmse` (163-ch) | `0.6461` | `0.8657 / 0.6243` | `0.7137 / 0.7257` | `0.7513 / 0.7003` | `0.8196 / 0.8637 / 0.8375` |
| Stage 2 Multimodal Supervised | `stage2_w2v2_supervised_fusion` | **`0.5779`** | **`0.8306`** / `0.6624` | **`0.6729`** / `0.7478` | `0.6876 / 0.7464` | `0.8647` / **`0.9016 / 0.8994`** |
| **Stage 2 Wav2Vec2 + TS-TCC** | **`stage2_w2v2_tstcc_finetune`** | `0.5902` | `0.8397` / **`0.6751`** | `0.6816` / **`0.7539`** | **`0.6814 / 0.7571`** | **`0.8655`** / `0.8958 / 0.8962` |
