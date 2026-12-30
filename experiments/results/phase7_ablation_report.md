# Phase 7: Baseline Comparisons & Controlled Ablation Report

## 1. Utterance-Level Official Test Set Comparison (`N = 2,500`, `125` unseen speakers)

| Run | Val Macro MAE | Test Macro MAE | Acc MAE / PCC | Flu MAE / PCC | Comp MAE | Pro MAE / PCC |
| --- | ---: | ---: | --- | --- | ---: | --- |
| `ridge_acoustic_baseline` | 0.6074 | 0.6462 | 0.9479 / 0.5638 | 0.7743 / 0.6829 | 0.0489 | 0.8139 / 0.6575 |
| `random_init_baseline` | 0.7665 | 0.7821 | 1.0109 / 0.4015 | 0.9537 / 0.4437 | 0.1968 | 0.9667 / 0.4172 |
| `supervised_baseline` | 0.6852 | 0.7405 | 0.9709 / 0.4604 | 0.8907 / 0.5582 | 0.2053 | 0.8951 / 0.5421 |
| `cnn_bigru_baseline` | 0.5788 | 0.6147 | 0.8765 / 0.5966 | 0.7288 / 0.7207 | 0.0891 | 0.7643 / 0.6963 |
| `tstcc_linear_probe` | 0.6626 | 0.7028 | 0.9190 / 0.5368 | 0.8556 / 0.5893 | 0.1486 | 0.8879 / 0.5710 |
| `tstcc_tc_only_finetune` | 0.6594 | 0.7491 | 0.9868 / 0.4483 | 0.9248 / 0.4953 | 0.1829 | 0.9018 / 0.4900 |
| `tstcc_cc_only_finetune` | 0.6411 | 0.6684 | 0.9105 / 0.5545 | 0.7824 / 0.6558 | 0.1751 | 0.8056 / 0.6414 |
| `tstcc_finetune` | 0.5865 | 0.6625 | 0.9057 / 0.5696 | 0.8015 / 0.6453 | 0.1184 | 0.8246 / 0.6328 |
| `tstcc_finetune_mse` | 0.6004 | 0.6539 | 0.8948 / 0.5910 | 0.7673 / 0.6725 | 0.1520 | 0.8017 / 0.6489 |
| `tstcc_finetune_l1` | 0.5866 | 0.6586 | 0.9010 / 0.5821 | 0.7983 / 0.6516 | 0.1142 | 0.8209 / 0.6425 |

## 2. Speaker-Level Official Test Set Comparison (`125` speakers)

| Run | Macro MAE | Accuracy PCC | Fluency PCC | Prosodic PCC |
| --- | ---: | ---: | ---: | ---: |
| `ridge_acoustic_baseline` | 0.4804 | 0.7485 | 0.8260 | 0.7932 |
| `random_init_baseline` | 0.6064 | 0.5750 | 0.5802 | 0.5409 |
| `supervised_baseline` | 0.5279 | 0.6607 | 0.7205 | 0.6923 |
| `cnn_bigru_baseline` | 0.4131 | 0.7864 | 0.8584 | 0.8331 |
| `tstcc_linear_probe` | 0.5338 | 0.6906 | 0.6981 | 0.6795 |
| `tstcc_tc_only_finetune` | 0.5701 | 0.6034 | 0.6006 | 0.5899 |
| `tstcc_cc_only_finetune` | 0.4625 | 0.7304 | 0.7828 | 0.7633 |
| `tstcc_finetune` | 0.4767 | 0.7583 | 0.7822 | 0.7667 |
| `tstcc_finetune_mse` | 0.4589 | 0.7780 | 0.8059 | 0.7749 |
| `tstcc_finetune_l1` | 0.4720 | 0.7656 | 0.7847 | 0.7736 |
