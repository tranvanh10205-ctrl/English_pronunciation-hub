# Official Test Set Evaluation Report (Phase 6)

## 1. Per-Target Utterance-Level Results (`test`: 2,500 utterances, 125 speakers)

| Model | Target | MAE | RMSE | Pearson r | Spearman rho | CCC |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| `train_mean_constant` | accuracy | 1.1326 | 1.5382 | N/A | N/A | N/A |
| `train_mean_constant` | fluency | 1.0821 | 1.4269 | N/A | N/A | N/A |
| `train_mean_constant` | completeness | 0.0402 | 0.5125 | N/A | N/A | N/A |
| `train_mean_constant` | prosodic | 1.1299 | 1.4336 | N/A | N/A | N/A |
| `supervised_baseline` | accuracy | 0.9709 | 1.3911 | 0.460423 | 0.464904 | 0.413573 |
| `supervised_baseline` | fluency | 0.8907 | 1.2071 | 0.558189 | 0.554905 | 0.513503 |
| `supervised_baseline` | completeness | 0.2053 | 0.5204 | 0.187305 | 0.044062 | 0.098387 |
| `supervised_baseline` | prosodic | 0.8951 | 1.2166 | 0.542074 | 0.533447 | 0.496759 |
| `tstcc_linear_probe` | accuracy | 0.9190 | 1.3042 | 0.53676 | 0.453884 | 0.459611 |
| `tstcc_linear_probe` | fluency | 0.8556 | 1.1528 | 0.589258 | 0.522434 | 0.517693 |
| `tstcc_linear_probe` | completeness | 0.1486 | 0.5262 | 0.013748 | 0.010561 | 0.005919 |
| `tstcc_linear_probe` | prosodic | 0.8879 | 1.1783 | 0.570989 | 0.501448 | 0.486199 |
| `tstcc_finetune` | accuracy | 0.9057 | 1.2903 | 0.569598 | 0.495088 | 0.446815 |
| `tstcc_finetune` | fluency | 0.8015 | 1.0928 | 0.645324 | 0.602528 | 0.55958 |
| `tstcc_finetune` | completeness | 0.1184 | 0.5236 | 0.016121 | -0.002963 | 0.006839 |
| `tstcc_finetune` | prosodic | 0.8246 | 1.1164 | 0.6328 | 0.584981 | 0.535637 |

## 2. Speaker-Level Aggregated Results (125 Test Speakers)

| Model | Accuracy PCC | Fluency PCC | Completeness MAE | Prosodic PCC | Macro MAE |
| --- | ---: | ---: | ---: | ---: | ---: |
| `supervised_baseline` | 0.6607 | 0.7205 | 0.1847 | 0.6923 | 0.5279 |
| `tstcc_linear_probe` | 0.6906 | 0.6981 | 0.1363 | 0.6795 | 0.5338 |
| `tstcc_finetune` | 0.7583 | 0.7822 | 0.0953 | 0.7667 | 0.4767 |

## 3. Completeness Skew Diagnostics (`== 10.0` vs `< 10.0`)

| Model | Subset | Count | True Mean | Pred Mean | MAE | RMSE |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| `supervised_baseline` | completeness_eq_10 | 2485 | 10.0000 | 9.8462 | 0.1750 | 0.2131 |
| `supervised_baseline` | completeness_lt_10 | 15 | 4.3467 | 9.5729 | 5.2262 | 6.1336 |
| `tstcc_linear_probe` | completeness_eq_10 | 2485 | 10.0000 | 9.9125 | 0.1160 | 0.1463 |
| `tstcc_linear_probe` | completeness_lt_10 | 15 | 4.3467 | 9.8939 | 5.5472 | 6.5266 |
| `tstcc_finetune` | completeness_eq_10 | 2485 | 10.0000 | 9.9985 | 0.0851 | 0.1139 |
| `tstcc_finetune` | completeness_lt_10 | 15 | 4.3467 | 9.9802 | 5.6335 | 6.5984 |
