# Stage 2 Evaluation vs Stage 1 & Phase 7 (Official Test Set, N=2,500)

## 1. Utterance-Level Comparison

| Run | Macro MAE | Acc MAE / PCC / CCC | Flu MAE / PCC / CCC | Pro MAE / PCC / CCC | Comp MAE / PCC |
| --- | ---: | --- | --- | --- | --- |
| `tstcc_finetune_mse` | 0.6539 | 0.8948 / 0.5910 / 0.5210 | 0.7673 / 0.6725 / 0.6312 | 0.8017 / 0.6489 / 0.5960 | 0.1520 / -0.0431 |
| `cnn_bigru_baseline` | 0.6147 | 0.8765 / 0.5966 / 0.5250 | 0.7288 / 0.7207 / 0.6888 | 0.7643 / 0.6963 / 0.6553 | 0.0891 / 0.0165 |
| `stage1_tstcc_bigru_cccmse` | 0.6432 | 0.8904 / 0.5974 / 0.5434 | 0.7509 / 0.6881 / 0.6272 | 0.7572 / 0.6803 / 0.6234 | 0.1745 / -0.0058 |
| `stage1_supervised_bigru_cccmse` | 0.6461 | 0.8657 / 0.6243 / 0.5610 | 0.7137 / 0.7257 / 0.6802 | 0.7513 / 0.7003 / 0.6446 | 0.2537 / 0.0290 |
| `stage2_w2v2_supervised_fusion` | 0.5779 | 0.8306 / 0.6624 / 0.6354 | 0.6729 / 0.7478 / 0.7340 | 0.6876 / 0.7464 / 0.7258 | 0.1207 / -0.0573 |
| `stage2_w2v2_tstcc_finetune` | 0.5902 | 0.8397 / 0.6751 / 0.6399 | 0.6816 / 0.7539 / 0.7267 | 0.6814 / 0.7571 / 0.7246 | 0.1581 / -0.0166 |

## 2. Speaker-Level Comparison (125 Test Speakers)

| Run | Macro MAE | Spk Acc PCC | Spk Flu PCC | Spk Pro PCC |
| --- | ---: | ---: | ---: | ---: |
| `tstcc_finetune_mse` | 0.4589 | 0.7780 | 0.8059 | 0.7749 |
| `cnn_bigru_baseline` | 0.4131 | 0.7864 | 0.8584 | 0.8331 |
| `stage1_tstcc_bigru_cccmse` | 0.4539 | 0.7648 | 0.7994 | 0.7946 |
| `stage1_supervised_bigru_cccmse` | 0.4515 | 0.8196 | 0.8637 | 0.8375 |
| `stage2_w2v2_supervised_fusion` | 0.3176 | 0.8647 | 0.9016 | 0.8994 |
| `stage2_w2v2_tstcc_finetune` | 0.3475 | 0.8655 | 0.8958 | 0.8962 |

## 3. Dedicated Sample-Weighted CTC Completeness Head (`12-d` Alignment Features)
- Best val config: `rare_weight=5.0`, `alpha=10.0`
- Test overall: MAE=`0.0771`, RMSE=`0.5057`, PCC=`0.163016`, Spearman=`0.107241`
- `completeness == 10.0` (n=2485): pred_mean=`9.9555`, MAE=`0.0445`
- `completeness < 10.0` (n=15, true_mean=`4.3467`): pred_mean=`9.8215`, MAE=`5.4749`, RMSE=`6.4617`
