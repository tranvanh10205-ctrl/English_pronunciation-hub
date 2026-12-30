# Stage 1 Improvement Evaluation vs Phase 7 Best (Official Test Set, N=2,500)

## 1. Utterance-Level Comparison

| Run | Macro MAE | Acc MAE / PCC / CCC | Flu MAE / PCC / CCC | Pro MAE / PCC / CCC | Comp MAE |
| --- | ---: | --- | --- | --- | ---: |
| `tstcc_finetune_mse` | 0.6539 | 0.8948 / 0.5910 / 0.5210 | 0.7673 / 0.6725 / 0.6312 | 0.8017 / 0.6489 / 0.5960 | 0.1520 |
| `cnn_bigru_baseline` | 0.6147 | 0.8765 / 0.5966 / 0.5250 | 0.7288 / 0.7207 / 0.6888 | 0.7643 / 0.6963 / 0.6553 | 0.0891 |
| `stage1_supervised_bigru_cccmse` | 0.6461 | 0.8657 / 0.6243 / 0.5610 | 0.7137 / 0.7257 / 0.6802 | 0.7513 / 0.7003 / 0.6446 | 0.2537 |
| `stage1_tstcc_bigru_mse` | 0.6438 | 0.8913 / 0.5945 / 0.5348 | 0.7579 / 0.6848 / 0.6129 | 0.7604 / 0.6770 / 0.6129 | 0.1655 |
| `stage1_tstcc_bigru_cccmse` | 0.6432 | 0.8904 / 0.5974 / 0.5434 | 0.7509 / 0.6881 / 0.6272 | 0.7572 / 0.6803 / 0.6234 | 0.1745 |

## 2. Prediction Spread (`pred_std` vs `true_std`) & Speaker-Level PCC (125 Speakers)

| Run | Acc pred_std (true=1.538) | Flu pred_std (true=1.425) | Pro pred_std (true=1.433) | Spk Acc PCC | Spk Flu PCC | Spk Pro PCC |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `tstcc_finetune_mse` | 0.9540 | 0.9950 | 0.9529 | 0.7780 | 0.8059 | 0.7749 |
| `cnn_bigru_baseline` | 0.9393 | 1.0663 | 1.0133 | 0.7864 | 0.8584 | 0.8331 |
| `stage1_supervised_bigru_cccmse` | 0.9682 | 0.9956 | 0.9488 | 0.8196 | 0.8637 | 0.8375 |
| `stage1_tstcc_bigru_mse` | 0.9635 | 0.8855 | 0.9134 | 0.7600 | 0.7948 | 0.7902 |
| `stage1_tstcc_bigru_cccmse` | 0.9884 | 0.9247 | 0.9416 | 0.7648 | 0.7994 | 0.7946 |
