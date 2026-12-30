"""Non-destructive Phase 0 inspection of SpeechOcean762 and runtime environment.

Generates concise JSON, Markdown, and plot reports under
``experiments/results/dataset_report/`` without modifying original dataset files
or printing full audio paths / raw annotation dumps.
"""

from __future__ import annotations

import csv
import hashlib
import json
import platform
import shutil
import sys
from collections import Counter
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import psutil
import soundfile as sf


TARGETS = ["accuracy", "fluency", "completeness", "prosodic"]
ALL_SCORE_KEYS = TARGETS + ["total"]


def parse_kaldi_two_col(path: Path) -> dict[str, str]:
    """Parse a 2-column Kaldi metadata file (whitespace-separated)."""
    mapping: dict[str, str] = {}
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            parts = line.split(maxsplit=1)
            key = parts[0]
            val = parts[1] if len(parts) > 1 else ""
            mapping[key] = val
    return mapping


def parse_kaldi_spk2utt(path: Path) -> dict[str, list[str]]:
    """Parse a Kaldi spk2utt file."""
    mapping: dict[str, list[str]] = {}
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            parts = line.strip().split()
            if parts:
                mapping[parts[0]] = parts[1:]
    return mapping


def inspect_environment(project_root: Path) -> dict[str, Any]:
    """Collect Python, PyTorch, CUDA, RAM, and disk statistics."""
    import torch

    vm = psutil.virtual_memory()
    disk_proj = shutil.disk_usage(project_root)

    torchaudio_status = "available"
    torchaudio_version = None
    try:
        import torchaudio  # type: ignore

        torchaudio_version = getattr(torchaudio, "__version__", "unknown")
    except Exception as exc:
        torchaudio_status = f"error: {type(exc).__name__}: {exc}"

    gpu_info: list[dict[str, Any]] = []
    if torch.cuda.is_available():
        for idx in range(torch.cuda.device_count()):
            props = torch.cuda.get_device_properties(idx)
            gpu_info.append(
                {
                    "index": idx,
                    "name": props.name,
                    "total_vram_gb": round(props.total_memory / (1024**3), 2),
                }
            )

    return {
        "python_version": sys.version.split()[0],
        "platform": platform.platform(),
        "torch_version": torch.__version__,
        "torch_cuda_version": torch.version.cuda,
        "cuda_available": bool(torch.cuda.is_available()),
        "gpu_devices": gpu_info,
        "torchaudio_status": torchaudio_status,
        "torchaudio_version": torchaudio_version,
        "ram_total_gb": round(vm.total / (1024**3), 2),
        "ram_available_gb": round(vm.available / (1024**3), 2),
        "disk_project_total_gb": round(disk_proj.total / (1024**3), 2),
        "disk_project_free_gb": round(disk_proj.free / (1024**3), 2),
    }


def inspect_splits(dataset_root: Path) -> tuple[dict[str, Any], dict[str, dict[str, str]]]:
    """Inspect official Kaldi train/test splits and speaker disjointness."""
    splits_meta: dict[str, dict[str, str]] = {}
    summary: dict[str, Any] = {}

    for split in ("train", "test"):
        split_dir = dataset_root / split
        wav_scp = parse_kaldi_two_col(split_dir / "wav.scp")
        utt2spk = parse_kaldi_two_col(split_dir / "utt2spk")
        spk2age = parse_kaldi_two_col(split_dir / "spk2age")
        spk2gender = parse_kaldi_two_col(split_dir / "spk2gender")
        text = parse_kaldi_two_col(split_dir / "text")
        spk2utt = parse_kaldi_spk2utt(split_dir / "spk2utt")

        splits_meta[split] = {
            "wav_scp": wav_scp,
            "utt2spk": utt2spk,
            "spk2age": spk2age,
            "spk2gender": spk2gender,
            "text": text,
        }

        ages = [int(v) for v in spk2age.values()] if spk2age else []
        genders = Counter(spk2gender.values())
        utts_per_spk = [len(v) for v in spk2utt.values()]

        summary[split] = {
            "utterance_count_wav_scp": len(wav_scp),
            "utterance_count_utt2spk": len(utt2spk),
            "utterance_count_text": len(text),
            "speaker_count": len(spk2utt),
            "gender_counts": dict(genders),
            "age_min": min(ages) if ages else None,
            "age_max": max(ages) if ages else None,
            "age_child_le_15_speakers": sum(1 for a in ages if a <= 15),
            "age_adult_gt_15_speakers": sum(1 for a in ages if a > 15),
            "utts_per_speaker_min": min(utts_per_spk) if utts_per_spk else 0,
            "utts_per_speaker_max": max(utts_per_spk) if utts_per_spk else 0,
            "utts_per_speaker_mean": round(float(np.mean(utts_per_spk)), 2) if utts_per_spk else 0.0,
        }

    train_spks = set(splits_meta["train"]["spk2age"].keys())
    test_spks = set(splits_meta["test"]["spk2age"].keys())
    train_utts = set(splits_meta["train"]["wav_scp"].keys())
    test_utts = set(splits_meta["test"]["wav_scp"].keys())
    train_texts = set(splits_meta["train"]["text"].values())
    test_texts = set(splits_meta["test"]["text"].values())

    summary["speaker_overlap_train_test"] = len(train_spks & test_spks)
    summary["utterance_overlap_train_test"] = len(train_utts & test_utts)
    summary["unique_sentences_train"] = len(train_texts)
    summary["unique_sentences_test"] = len(test_texts)
    summary["shared_sentences_train_test"] = len(train_texts & test_texts)
    return summary, splits_meta


def inspect_extra_csvs(dataset_root: Path) -> dict[str, Any]:
    """Summarize existing metadata_check.csv and metadata_split.csv without dumping paths."""
    result: dict[str, Any] = {}
    for fname in ("metadata_check.csv", "metadata_split.csv"):
        fpath = dataset_root / fname
        if not fpath.exists():
            result[fname] = {"exists": False}
            continue
        with fpath.open("r", encoding="utf-8") as handle:
            reader = csv.DictReader(handle)
            rows = list(reader)
            cols = reader.fieldnames or []
        info: dict[str, Any] = {"exists": True, "row_count": len(rows), "columns": cols}
        if "split" in cols:
            info["split_counts"] = dict(Counter(r["split"] for r in rows))
        if "split_final" in cols:
            info["split_final_counts"] = dict(Counter(r["split_final"] for r in rows))
            # Check if split_final differs from split or has speaker overlap
            split_final_spks: dict[str, set[str]] = {}
            for r in rows:
                split_final_spks.setdefault(r["split_final"], set()).add(r["speaker_id"])
            keys = list(split_final_spks.keys())
            overlaps = {}
            for i in range(len(keys)):
                for j in range(i + 1, len(keys)):
                    a, b = keys[i], keys[j]
                    overlaps[f"{a}_vs_{b}"] = len(split_final_spks[a] & split_final_spks[b])
            info["split_final_speaker_counts"] = {k: len(v) for k, v in split_final_spks.items()}
            info["split_final_speaker_overlaps"] = overlaps
        if "label" in cols:
            info["label_counts"] = dict(Counter(r["label"] for r in rows))
        result[fname] = info
    return result


def inspect_audio_files(
    dataset_root: Path, splits_meta: dict[str, dict[str, Any]]
) -> tuple[dict[str, Any], pd.DataFrame]:
    """Validate audio files referenced in wav.scp and detect orphans/corruption/duplicates."""
    referenced: dict[str, tuple[str, str]] = {}
    missing_files = 0
    corrupted_files = 0
    zero_frame_files = 0
    sample_rates: Counter[int] = Counter()
    channels: Counter[int] = Counter()
    subtypes: Counter[str] = Counter()
    formats: Counter[str] = Counter()
    hash_counts: Counter[str] = Counter()
    records: list[dict[str, Any]] = []

    for split in ("train", "test"):
        wav_scp = splits_meta[split]["wav_scp"]
        utt2spk = splits_meta[split]["utt2spk"]
        for utt_id, rel_wav in wav_scp.items():
            wav_path = dataset_root / rel_wav
            referenced[str(wav_path.resolve())] = (split, utt_id)
            if not wav_path.exists():
                missing_files += 1
                continue
            try:
                info = sf.info(str(wav_path))
                if info.frames <= 0:
                    zero_frame_files += 1
                sample_rates[info.samplerate] += 1
                channels[info.channels] += 1
                subtypes[info.subtype] += 1
                formats[info.format] += 1
                # Hash audio bytes to detect exact duplicate files
                digest = hashlib.md5(wav_path.read_bytes()).hexdigest()
                hash_counts[digest] += 1
                records.append(
                    {
                        "utt_id": utt_id,
                        "split": split,
                        "speaker_id": utt2spk.get(utt_id, ""),
                        "duration_sec": info.duration,
                        "samplerate": info.samplerate,
                        "frames": info.frames,
                    }
                )
            except Exception:
                corrupted_files += 1

    all_disk_wavs = list((dataset_root / "WAVE").rglob("*.WAV"))
    unreferenced_disk_wavs = sum(1 for p in all_disk_wavs if str(p.resolve()) not in referenced)
    duplicate_audio_groups = sum(1 for c in hash_counts.values() if c > 1)
    duplicate_audio_extra_files = sum(c - 1 for c in hash_counts.values() if c > 1)

    df_audio = pd.DataFrame(records)
    dur = df_audio["duration_sec"]
    audio_summary = {
        "total_referenced": len(referenced),
        "total_disk_wavs": len(all_disk_wavs),
        "unreferenced_disk_wavs": unreferenced_disk_wavs,
        "missing_files": missing_files,
        "corrupted_files": corrupted_files,
        "zero_frame_files": zero_frame_files,
        "duplicate_audio_groups": duplicate_audio_groups,
        "duplicate_audio_extra_files": duplicate_audio_extra_files,
        "sample_rates": dict(sample_rates),
        "channels": dict(channels),
        "subtypes": dict(subtypes),
        "formats": dict(formats),
        "duration_sec": {
            "min": round(float(dur.min()), 4),
            "p05": round(float(dur.quantile(0.05)), 4),
            "median": round(float(dur.median()), 4),
            "mean": round(float(dur.mean()), 4),
            "p95": round(float(dur.quantile(0.95)), 4),
            "p99": round(float(dur.quantile(0.99)), 4),
            "max": round(float(dur.max()), 4),
            "total_hours": round(float(dur.sum() / 3600.0), 3),
        },
    }
    return audio_summary, df_audio


def inspect_annotations(
    dataset_root: Path, splits_meta: dict[str, dict[str, Any]]
) -> tuple[dict[str, Any], pd.DataFrame]:
    """Inspect scores.json and scores-detail.json schema, ranges, and correlations."""
    scores_path = dataset_root / "resource" / "scores.json"
    detail_path = dataset_root / "resource" / "scores-detail.json"

    with scores_path.open("r", encoding="utf-8") as handle:
        scores = json.load(handle)
    with detail_path.open("r", encoding="utf-8") as handle:
        detail = json.load(handle)

    utt_to_split: dict[str, str] = {}
    for split in ("train", "test"):
        for utt_id in splits_meta[split]["wav_scp"]:
            utt_to_split[utt_id] = split

    missing_score_entries = [u for u in utt_to_split if u not in scores]
    extra_score_entries = [u for u in scores if u not in utt_to_split]

    rows: list[dict[str, Any]] = []
    missing_fields = Counter()
    invalid_values = Counter()
    detail_comp_vals: list[float] = []

    for utt_id, entry in scores.items():
        row: dict[str, Any] = {
            "utt_id": utt_id,
            "split": utt_to_split.get(utt_id, "unknown"),
            "num_words": len(entry.get("words", [])),
        }
        for key in ALL_SCORE_KEYS:
            if key not in entry or entry[key] is None:
                missing_fields[key] += 1
                row[key] = np.nan
            else:
                val = float(entry[key])
                if not np.isfinite(val) or val < 0.0 or val > 10.0:
                    invalid_values[key] += 1
                row[key] = val

        # Check completeness scale in scores-detail.json vs scores.json
        if utt_id in detail and "completeness" in detail[utt_id]:
            det_comp = detail[utt_id]["completeness"]
            if isinstance(det_comp, list) and det_comp:
                detail_comp_vals.extend(float(x) for x in det_comp)
                row["detail_completeness_mean_x10"] = float(np.mean(det_comp)) * 10.0
        rows.append(row)

    df_scores = pd.DataFrame(rows)
    df_scores["mean_4_targets"] = df_scores[TARGETS].mean(axis=1)
    df_scores["total_minus_mean4"] = df_scores["total"] - df_scores["mean_4_targets"]

    score_stats: dict[str, Any] = {}
    for split_name, sub_df in [("all", df_scores), ("train", df_scores[df_scores["split"] == "train"]), ("test", df_scores[df_scores["split"] == "test"])]:
        split_stats: dict[str, Any] = {}
        for col in ALL_SCORE_KEYS:
            s = sub_df[col]
            split_stats[col] = {
                "count": int(s.count()),
                "missing": int(s.isna().sum()),
                "min": round(float(s.min()), 4),
                "max": round(float(s.max()), 4),
                "mean": round(float(s.mean()), 4),
                "std": round(float(s.std()), 4),
                "median": round(float(s.median()), 4),
                "nunique": int(s.nunique()),
            }
        score_stats[split_name] = split_stats

    corr_pearson = df_scores[ALL_SCORE_KEYS].corr(method="pearson").round(4).to_dict()
    corr_spearman = df_scores[ALL_SCORE_KEYS].corr(method="spearman").round(4).to_dict()

    diff_series = df_scores["total_minus_mean4"]
    exact_equal_count = int((diff_series.abs() < 1e-6).sum())

    ann_summary = {
        "scores_json_count": len(scores),
        "scores_detail_json_count": len(detail),
        "missing_score_entries": len(missing_score_entries),
        "extra_score_entries": len(extra_score_entries),
        "missing_fields": dict(missing_fields),
        "invalid_values_outside_0_10": dict(invalid_values),
        "completeness_scale_note": {
            "scores_json_min_max": [float(df_scores["completeness"].min()), float(df_scores["completeness"].max())],
            "scores_json_unique_values": sorted(float(x) for x in df_scores["completeness"].unique()),
            "scores_detail_completeness_min_max": [min(detail_comp_vals), max(detail_comp_vals)],
        },
        "total_vs_mean_of_4_targets": {
            "exact_equal_count": exact_equal_count,
            "exact_equal_pct": round(100.0 * exact_equal_count / len(df_scores), 2),
            "diff_min": round(float(diff_series.min()), 4),
            "diff_max": round(float(diff_series.max()), 4),
            "diff_mean": round(float(diff_series.mean()), 4),
            "mae": round(float(diff_series.abs().mean()), 4),
        },
        "score_stats": score_stats,
        "correlation_pearson": corr_pearson,
        "correlation_spearman": corr_spearman,
    }
    return ann_summary, df_scores


def generate_plots(
    out_dir: Path, df_audio: pd.DataFrame, df_scores: pd.DataFrame
) -> list[str]:
    """Generate concise visualizations for distributions, correlations, and durations."""
    created: list[str] = []

    # 1. Target distributions (train vs test)
    fig, axes = plt.subplots(2, 3, figsize=(13, 7))
    axes_flat = axes.flatten()
    for idx, col in enumerate(ALL_SCORE_KEYS):
        ax = axes_flat[idx]
        for split, color in [("train", "#2b6cb0"), ("test", "#dd6b20")]:
            sub = df_scores[df_scores["split"] == split][col]
            ax.hist(sub, bins=np.arange(-0.25, 10.75, 0.5), alpha=0.55, label=split, density=True, color=color)
        ax.set_title(f"{col} (train vs test)")
        ax.set_xlabel("Score")
        ax.set_ylabel("Density")
        ax.legend(fontsize=8)
    axes_flat[-1].axis("off")
    fig.tight_layout()
    p1 = out_dir / "score_distributions.png"
    fig.savefig(p1, dpi=150)
    plt.close(fig)
    created.append(p1.name)

    # 2. Correlation matrix heatmap
    corr = df_scores[ALL_SCORE_KEYS].corr(method="pearson")
    fig, ax = plt.subplots(figsize=(6.5, 5.5))
    im = ax.imshow(corr.values, vmin=-1, vmax=1, cmap="coolwarm")
    ax.set_xticks(range(len(ALL_SCORE_KEYS)))
    ax.set_yticks(range(len(ALL_SCORE_KEYS)))
    ax.set_xticklabels(ALL_SCORE_KEYS, rotation=30, ha="right")
    ax.set_yticklabels(ALL_SCORE_KEYS)
    for i in range(len(ALL_SCORE_KEYS)):
        for j in range(len(ALL_SCORE_KEYS)):
            ax.text(j, i, f"{corr.values[i, j]:.2f}", ha="center", va="center", color="black", fontsize=9)
    fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    ax.set_title("Pearson Correlation Across Targets and Total")
    fig.tight_layout()
    p2 = out_dir / "target_correlations.png"
    fig.savefig(p2, dpi=150)
    plt.close(fig)
    created.append(p2.name)

    # 3. Audio duration distribution
    fig, ax = plt.subplots(figsize=(7.5, 4.2))
    for split, color in [("train", "#2b6cb0"), ("test", "#dd6b20")]:
        sub = df_audio[df_audio["split"] == split]["duration_sec"]
        ax.hist(sub, bins=40, alpha=0.55, label=f"{split} (n={len(sub)})", color=color)
    ax.set_title("Audio Duration Distribution (seconds)")
    ax.set_xlabel("Duration (sec)")
    ax.set_ylabel("Utterance count")
    ax.legend()
    fig.tight_layout()
    p3 = out_dir / "duration_distribution.png"
    fig.savefig(p3, dpi=150)
    plt.close(fig)
    created.append(p3.name)

    return created


def write_markdown_report(out_dir: Path, summary: dict[str, Any]) -> None:
    """Write a concise human-readable Markdown report from summary statistics."""
    env = summary["environment"]
    splits = summary["splits"]
    audio = summary["audio"]
    ann = summary["annotations"]
    csvs = summary["extra_csvs"]

    lines = [
        "# SpeechOcean762 Dataset & Environment Inspection Report (Phase 0)",
        "",
        "## 1. Environment",
        f"- Python: `{env['python_version']}` ({env['platform']})",
        f"- PyTorch: `{env['torch_version']}` | CUDA version: `{env['torch_cuda_version']}` | `cuda.is_available()`: `{env['cuda_available']}`",
        f"- `torchaudio`: `{env['torchaudio_status']}`",
        f"- System RAM: `{env['ram_available_gb']} GB` free / `{env['ram_total_gb']} GB` total",
        f"- Project Disk: `{env['disk_project_free_gb']} GB` free / `{env['disk_project_total_gb']} GB` total",
        "",
        "## 2. Official Splits & Speaker Disjointness",
        f"- Train: `{splits['train']['utterance_count_wav_scp']}` utterances, `{splits['train']['speaker_count']}` speakers (gender: {splits['train']['gender_counts']}, age {splits['train']['age_min']}–{splits['train']['age_max']})",
        f"- Test: `{splits['test']['utterance_count_wav_scp']}` utterances, `{splits['test']['speaker_count']}` speakers (gender: {splits['test']['gender_counts']}, age {splits['test']['age_min']}–{splits['test']['age_max']})",
        f"- Speaker overlap (train vs test): `{splits['speaker_overlap_train_test']}`",
        f"- Utterance overlap (train vs test): `{splits['utterance_overlap_train_test']}`",
        f"- Shared prompt sentences (train vs test): `{splits['shared_sentences_train_test']}` (train unique: `{splits['unique_sentences_train']}`, test unique: `{splits['unique_sentences_test']}`)",
        "",
        "## 3. Pre-existing Auxiliary CSVs in `data/speechocean762/`",
        f"- `metadata_check.csv`: rows=`{csvs['metadata_check.csv'].get('row_count')}`, cols=`{csvs['metadata_check.csv'].get('columns')}`",
        f"- `metadata_split.csv`: rows=`{csvs['metadata_split.csv'].get('row_count')}`, `split_final`={csvs['metadata_split.csv'].get('split_final_counts')}, speaker_overlaps={csvs['metadata_split.csv'].get('split_final_speaker_overlaps')}",
        "",
        "## 4. Audio Format & Integrity",
        f"- Total referenced WAVs: `{audio['total_referenced']}` | Disk WAVs under `WAVE/`: `{audio['total_disk_wavs']}` | Unreferenced: `{audio['unreferenced_disk_wavs']}`",
        f"- Missing: `{audio['missing_files']}` | Corrupted: `{audio['corrupted_files']}` | Zero-frame: `{audio['zero_frame_files']}`",
        f"- Exact duplicate audio hashes: `{audio['duplicate_audio_groups']}` groups (`{audio['duplicate_audio_extra_files']}` extra files)",
        f"- Sample rates: `{audio['sample_rates']}` | Channels: `{audio['channels']}` | Subtype: `{audio['subtypes']}`",
        f"- Duration (sec): min=`{audio['duration_sec']['min']}`, p05=`{audio['duration_sec']['p05']}`, median=`{audio['duration_sec']['median']}`, mean=`{audio['duration_sec']['mean']}`, p95=`{audio['duration_sec']['p95']}`, p99=`{audio['duration_sec']['p99']}`, max=`{audio['duration_sec']['max']}` (total `{audio['duration_sec']['total_hours']}` hours)",
        "",
        "## 5. Annotations & Target Distributions (`scores.json`)",
        f"- Entries: `{ann['scores_json_count']}` | Missing fields: `{ann['missing_fields']}` | Outside [0, 10]: `{ann['invalid_values_outside_0_10']}`",
        f"- Completeness scale: `scores.json` uses `{ann['completeness_scale_note']['scores_json_min_max']}` (unique: `{ann['completeness_scale_note']['scores_json_unique_values']}`), whereas `scores-detail.json` uses `{ann['completeness_scale_note']['scores_detail_completeness_min_max']}`",
        f"- `total` vs mean(4 targets): exact match on `{ann['total_vs_mean_of_4_targets']['exact_equal_count']}`/`{ann['scores_json_count']}` (`{ann['total_vs_mean_of_4_targets']['exact_equal_pct']}%`), MAE=`{ann['total_vs_mean_of_4_targets']['mae']}`, diff range=`[{ann['total_vs_mean_of_4_targets']['diff_min']}, {ann['total_vs_mean_of_4_targets']['diff_max']}]`",
        "",
        "| Target | Split | Min | Max | Mean | Std | Median | Unique |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for split_name in ("train", "test"):
        for col in ALL_SCORE_KEYS:
            st = ann["score_stats"][split_name][col]
            lines.append(
                f"| {col} | {split_name} | {st['min']} | {st['max']} | {st['mean']} | {st['std']} | {st['median']} | {st['nunique']} |"
            )

    lines.extend(["", "## 6. Pearson Correlation (`all`)"])
    lines.append("| | " + " | ".join(ALL_SCORE_KEYS) + " |")
    lines.append("| --- | " + " | ".join(["---:"] * len(ALL_SCORE_KEYS)) + " |")
    for row_k in ALL_SCORE_KEYS:
        vals = " | ".join(f"{ann['correlation_pearson'][row_k][col_k]:.4f}" for col_k in ALL_SCORE_KEYS)
        lines.append(f"| {row_k} | {vals} |")

    (out_dir / "dataset_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    project_root = Path(__file__).resolve().parent.parent
    dataset_root = project_root / "data" / "speechocean762"
    out_dir = project_root / "experiments" / "results" / "dataset_report"
    out_dir.mkdir(parents=True, exist_ok=True)

    env_summary = inspect_environment(project_root)
    split_summary, splits_meta = inspect_splits(dataset_root)
    csv_summary = inspect_extra_csvs(dataset_root)
    audio_summary, df_audio = inspect_audio_files(dataset_root, splits_meta)
    ann_summary, df_scores = inspect_annotations(dataset_root, splits_meta)
    plot_files = generate_plots(out_dir, df_audio, df_scores)

    summary = {
        "environment": env_summary,
        "splits": split_summary,
        "extra_csvs": csv_summary,
        "audio": audio_summary,
        "annotations": ann_summary,
        "generated_plots": plot_files,
    }
    (out_dir / "summary.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8"
    )
    write_markdown_report(out_dir, summary)
    print(f"Report written to {out_dir}")


if __name__ == "__main__":
    main()
