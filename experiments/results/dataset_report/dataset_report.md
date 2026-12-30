# SpeechOcean762 Dataset & Environment Inspection Report (Phase 0)

## 1. Environment
- Python: `3.13.9` (Windows-11-10.0.26300-SP0)
- PyTorch: `2.12.0+cpu` | CUDA version: `None` | `cuda.is_available()`: `False`
- `torchaudio`: `error: OSError: Could not load this library: C:\Users\fpt1174\AppData\Local\Programs\Python\Python313\Lib\site-packages\torchaudio\lib\libtorchaudio.pyd`
- System RAM: `9.9 GB` free / `23.71 GB` total
- Project Disk: `140.18 GB` free / `292.97 GB` total

## 2. Official Splits & Speaker Disjointness
- Train: `2500` utterances, `125` speakers (gender: {'m': 58, 'f': 67}, age 6–37)
- Test: `2500` utterances, `125` speakers (gender: {'m': 67, 'f': 58}, age 6–43)
- Speaker overlap (train vs test): `0`
- Utterance overlap (train vs test): `0`
- Shared prompt sentences (train vs test): `52` (train unique: `2500`, test unique: `2499`)

## 3. Pre-existing Auxiliary CSVs in `data/speechocean762/`
- `metadata_check.csv`: rows=`5000`, cols=`['\ufeffsplit', 'utt_id', 'speaker_id', 'text', 'total', 'wav_path']`
- `metadata_split.csv`: rows=`5000`, `split_final`={'train': 2000, 'val': 500, 'test': 2500}, speaker_overlaps={'train_vs_val': 0, 'train_vs_test': 0, 'val_vs_test': 0}

## 4. Audio Format & Integrity
- Total referenced WAVs: `5000` | Disk WAVs under `WAVE/`: `5245` | Unreferenced: `245`
- Missing: `0` | Corrupted: `0` | Zero-frame: `0`
- Exact duplicate audio hashes: `0` groups (`0` extra files)
- Sample rates: `{16000: 5000}` | Channels: `{1: 5000}` | Subtype: `{'PCM_16': 5000}`
- Duration (sec): min=`1.59`, p05=`2.404`, median=`3.5255`, mean=`4.0086`, p95=`7.432`, p99=`11.0745`, max=`20.408` (total `5.567` hours)

## 5. Annotations & Target Distributions (`scores.json`)
- Entries: `5000` | Missing fields: `{}` | Outside [0, 10]: `{}`
- Completeness scale: `scores.json` uses `[0.0, 10.0]` (unique: `[0.0, 1.7, 5.0, 6.0, 6.7, 7.1, 7.5, 8.0, 8.6, 8.9, 9.0, 10.0]`), whereas `scores-detail.json` uses `[0.0, 1.0]`
- `total` vs mean(4 targets): exact match on `136`/`5000` (`2.72%`), MAE=`1.0032`, diff range=`[-4.0, 0.5]`

| Target | Split | Min | Max | Mean | Std | Median | Unique |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| accuracy | train | 3.0 | 10.0 | 7.6184 | 1.6946 | 8.0 | 8 |
| fluency | train | 1.0 | 10.0 | 7.7284 | 1.5552 | 8.0 | 10 |
| completeness | train | 6.7 | 10.0 | 9.9938 | 0.1083 | 10.0 | 6 |
| prosodic | train | 1.0 | 10.0 | 7.4224 | 1.5028 | 8.0 | 10 |
| total | train | 2.0 | 10.0 | 7.1812 | 1.6687 | 8.0 | 9 |
| accuracy | test | 1.0 | 10.0 | 7.6956 | 1.5385 | 8.0 | 9 |
| fluency | test | 0.0 | 10.0 | 7.8396 | 1.4253 | 8.0 | 10 |
| completeness | test | 0.0 | 10.0 | 9.9661 | 0.5118 | 10.0 | 10 |
| prosodic | test | 0.0 | 10.0 | 7.5016 | 1.4335 | 8.0 | 10 |
| total | test | 0.0 | 10.0 | 7.2632 | 1.5496 | 8.0 | 11 |

## 6. Pearson Correlation (`all`)
| | accuracy | fluency | completeness | prosodic | total |
| --- | ---: | ---: | ---: | ---: | ---: |
| accuracy | 1.0000 | 0.7928 | 0.1365 | 0.7829 | 0.9490 |
| fluency | 0.7928 | 1.0000 | 0.2281 | 0.9243 | 0.8513 |
| completeness | 0.1365 | 0.2281 | 1.0000 | 0.2233 | 0.2076 |
| prosodic | 0.7829 | 0.9243 | 0.2233 | 1.0000 | 0.8566 |
| total | 0.9490 | 0.8513 | 0.2076 | 0.8566 | 1.0000 |
