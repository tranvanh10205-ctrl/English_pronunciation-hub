# Evaluation Methodology & Phase 6 Test Results

Implemented in `src/pronunciation/evaluation/{metrics,evaluator}.py` and `scripts/evaluate.py`.

## Evaluation Protocol
- Evaluated on the untouched official `test` partition (`2,500` utterances, `125` unseen speakers) using `ckp_best.pt` checkpoints selected strictly by `val_loss`.
- Each of the four primary targets (`accuracy`, `fluency`, `completeness`, `prosodic`) is evaluated independently using `MAE`, `RMSE`, `Pearson r`, `Spearman rho`, and `CCC` at both utterance level and speaker-aggregated level.
- `total` is preserved strictly as metadata for correlation analysis (`true_vs_total_pcc`, `pred_vs_total_pcc`).

## Official Test Results Summary (Utterance-Level, N=2,500)

| Model | Target | MAE | RMSE | Pearson r | Spearman rho | CCC |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| `train_mean_constant` | accuracy | 1.1326 | 1.5382 | N/A | N/A | N/A |
| `train_mean_constant` | fluency | 1.0821 | 1.4269 | N/A | N/A | N/A |
| `train_mean_constant` | completeness | **0.0402** | **0.5125** | N/A | N/A | N/A |
| `train_mean_constant` | prosodic | 1.1299 | 1.4336 | N/A | N/A | N/A |
| `supervised_baseline` | accuracy | 0.9709 | 1.3911 | 0.4604 | 0.4649 | 0.4136 |
| `supervised_baseline` | fluency | 0.8907 | 1.2071 | 0.5582 | 0.5549 | 0.5135 |
| `supervised_baseline` | completeness | 0.2053 | 0.5204 | 0.1873 | 0.0441 | 0.0984 |
| `supervised_baseline` | prosodic | 0.8951 | 1.2166 | 0.5421 | 0.5334 | 0.4968 |
| `tstcc_linear_probe` | accuracy | 0.9190 | 1.3042 | 0.5368 | 0.4539 | 0.4596 |
| `tstcc_linear_probe` | fluency | 0.8556 | 1.1528 | 0.5893 | 0.5224 | 0.5177 |
| `tstcc_linear_probe` | completeness | 0.1486 | 0.5262 | 0.0137 | 0.0106 | 0.0059 |
| `tstcc_linear_probe` | prosodic | 0.8879 | 1.1783 | 0.5710 | 0.5014 | 0.4862 |
| **`tstcc_finetune`** | accuracy | **0.9057** | **1.2903** | **0.5696** | **0.4951** | **0.4468** |
| **`tstcc_finetune`** | fluency | **0.8015** | **1.0928** | **0.6453** | **0.6025** | **0.5596** |
| `tstcc_finetune` | completeness | 0.1184 | 0.5236 | 0.0161 | -0.0030 | 0.0068 |
| **`tstcc_finetune`** | prosodic | **0.8246** | **1.1164** | **0.6328** | **0.5850** | **0.5356** |

## Key Diagnostic Findings
1. **TS-TCC SSL representation transfer:** `tstcc_finetune` improves test Pearson $r$ over `supervised_baseline` by `+0.109` on `accuracy`, `+0.087` on `fluency`, and `+0.091` on `prosodic` (and at speaker level reaches `0.7583`, `0.7822`, and `0.7667` respectively). Even `tstcc_linear_probe` (frozen encoder) outperforms `supervised_baseline` on utterance-level PCC and MAE for those three criteria.
2. **Completeness limitation (honest failure mode):** Because `99.4%` (`2,485/2,500`) of test samples have `completeness == 10.0` and acoustic-only inputs lack reference text alignment, all acoustic models predict near `10.0` on the `15` incomplete utterances (`completeness < 10.0`, true mean `4.35`, predicted `9.57–9.98`, MAE `5.23–5.63`) and cannot beat the trivial `train_mean_constant` baseline on `completeness` MAE.

Full JSON and plot artifacts: `experiments/results/phase6_evaluation_summary.json`, `experiments/results/phase6_evaluation_report.md`, and `experiments/plots/`.
