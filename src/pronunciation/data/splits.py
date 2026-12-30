"""Speaker-disjoint manifest construction for SpeechOcean762.

Reads official Kaldi metadata (``train/`` and ``test/``) and ``resource/scores.json``
without modifying any raw dataset files. Creates a speaker-disjoint validation split
strictly from the official ``train`` speakers and preserves ``test`` untouched.
"""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd


PRIMARY_TARGETS = ("accuracy", "fluency", "completeness", "prosodic")


def _parse_two_col(path: Path) -> dict[str, str]:
    mapping: dict[str, str] = {}
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            parts = line.split(maxsplit=1)
            mapping[parts[0]] = parts[1] if len(parts) > 1 else ""
    return mapping


def load_official_records(dataset_root: str | Path) -> pd.DataFrame:
    """Load official train and test utterance records joined with scores.json."""
    root = Path(dataset_root)
    scores_path = root / "resource" / "scores.json"
    if not scores_path.exists():
        raise FileNotFoundError(f"Missing scores.json at {scores_path}")

    with scores_path.open("r", encoding="utf-8") as handle:
        scores = json.load(handle)

    records: list[dict[str, Any]] = []
    for official_split in ("train", "test"):
        split_dir = root / official_split
        wav_scp = _parse_two_col(split_dir / "wav.scp")
        utt2spk = _parse_two_col(split_dir / "utt2spk")
        spk2age = _parse_two_col(split_dir / "spk2age")
        spk2gender = _parse_two_col(split_dir / "spk2gender")
        texts = _parse_two_col(split_dir / "text")

        for utt_id, rel_wav in wav_scp.items():
            if utt_id not in scores:
                raise KeyError(f"Utterance {utt_id} missing from scores.json")
            entry = scores[utt_id]
            spk_id = utt2spk[utt_id]
            wav_file = root / rel_wav
            if not wav_file.exists():
                raise FileNotFoundError(f"Referenced WAV file missing for {utt_id}")

            row: dict[str, Any] = {
                "utt_id": utt_id,
                "speaker_id": spk_id,
                "official_split": official_split,
                "age": int(spk2age[spk_id]),
                "gender": spk2gender[spk_id],
                "text": texts[utt_id],
                "wav_relpath": rel_wav.replace("\\", "/"),
                "total": float(entry["total"]),
            }
            for target in PRIMARY_TARGETS:
                val = float(entry[target])
                if not np.isfinite(val) or val < 0.0 or val > 10.0:
                    raise ValueError(f"Invalid score {target}={val} for {utt_id}")
                row[target] = val
            records.append(row)

    df = pd.DataFrame(records)
    _verify_official_disjointness(df)
    return df


def _verify_official_disjointness(df: pd.DataFrame) -> None:
    train_spks = set(df.loc[df["official_split"] == "train", "speaker_id"])
    test_spks = set(df.loc[df["official_split"] == "test", "speaker_id"])
    if train_spks & test_spks:
        raise RuntimeError(f"Speaker leakage between official train and test: {len(train_spks & test_spks)}")


def make_speaker_disjoint_val_split(
    df: pd.DataFrame,
    val_speaker_fraction: float = 0.2,
    seed: int = 42,
) -> pd.DataFrame:
    """Assign ``split`` ('train', 'val', 'test') with zero speaker overlap.

    Validation speakers are sampled strictly from ``official_split == 'train'``,
    stratified by age group (child <= 15 vs adult > 15), gender, and whether the
    speaker has any utterance with completeness < 10.0.
    """
    if not (0.0 < val_speaker_fraction < 0.5):
        raise ValueError(f"val_speaker_fraction must be in (0, 0.5), got {val_speaker_fraction}")

    out = df.copy()
    train_df = out[out["official_split"] == "train"]

    spk_groups: dict[tuple[str, str, int], list[str]] = defaultdict(list)
    for spk_id, grp in train_df.groupby("speaker_id", sort=True):
        age_bucket = "child" if int(grp["age"].iloc[0]) <= 15 else "adult"
        gender = str(grp["gender"].iloc[0])
        has_incomplete = int((grp["completeness"] < 10.0).any())
        spk_groups[(age_bucket, gender, has_incomplete)].append(str(spk_id))

    rng = np.random.default_rng(seed)
    all_train_spks = sorted(train_df["speaker_id"].unique().tolist())
    target_val_spks = max(1, int(round(len(all_train_spks) * val_speaker_fraction)))

    val_spks: set[str] = set()
    # Proportional allocation across strata with deterministic rounding
    strata_items = sorted(spk_groups.items())
    remainders: list[tuple[float, str]] = []
    for key, spks in strata_items:
        spks_sorted = sorted(spks)
        rng.shuffle(spks_sorted)
        exact = len(spks_sorted) * val_speaker_fraction
        take = int(np.floor(exact))
        val_spks.update(spks_sorted[:take])
        if take < len(spks_sorted):
            remainders.append((exact - take, spks_sorted[take]))

    # Fill remaining quota from largest fractional remainders deterministically
    remainders.sort(key=lambda item: (-item[0], item[1]))
    for _, spk in remainders:
        if len(val_spks) >= target_val_spks:
            break
        val_spks.add(spk)

    def _assign_split(row: pd.Series) -> str:
        if row["official_split"] == "test":
            return "test"
        return "val" if row["speaker_id"] in val_spks else "train"

    out["split"] = out.apply(_assign_split, axis=1)
    verify_split_disjointness(out)
    return out


def verify_split_disjointness(df: pd.DataFrame) -> dict[str, Any]:
    """Assert zero speaker and utterance overlap across train, val, and test."""
    splits = ("train", "val", "test")
    spk_sets = {s: set(df.loc[df["split"] == s, "speaker_id"]) for s in splits}
    utt_sets = {s: set(df.loc[df["split"] == s, "utt_id"]) for s in splits}

    for i, a in enumerate(splits):
        for b in splits[i + 1 :]:
            if spk_sets[a] & spk_sets[b]:
                raise AssertionError(f"Speaker overlap between {a} and {b}!")
            if utt_sets[a] & utt_sets[b]:
                raise AssertionError(f"Utterance overlap between {a} and {b}!")

    summary: dict[str, Any] = {}
    for s in splits:
        sub = df[df["split"] == s]
        summary[s] = {
            "utterances": int(len(sub)),
            "speakers": int(len(spk_sets[s])),
            "child_speakers": int(sub.groupby("speaker_id")["age"].first().le(15).sum()),
            "adult_speakers": int(sub.groupby("speaker_id")["age"].first().gt(15).sum()),
            "completeness_lt_10_utts": int((sub["completeness"] < 10.0).sum()),
            "target_means": {t: round(float(sub[t].mean()), 4) for t in PRIMARY_TARGETS + ("total",)},
        }
    return summary


def build_and_save_splits(
    raw_root: str | Path,
    splits_dir: str | Path,
    metadata_dir: str | Path,
    val_speaker_fraction: float = 0.2,
    seed: int = 42,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Build speaker-disjoint splits and write CSV manifests + JSON summary."""
    df = load_official_records(raw_root)
    df = make_speaker_disjoint_val_split(df, val_speaker_fraction=val_speaker_fraction, seed=seed)
    summary = verify_split_disjointness(df)

    splits_path = Path(splits_dir)
    metadata_path = Path(metadata_dir)
    splits_path.mkdir(parents=True, exist_ok=True)
    metadata_path.mkdir(parents=True, exist_ok=True)

    for split_name in ("train", "val", "test"):
        sub = df[df["split"] == split_name].sort_values("utt_id").reset_index(drop=True)
        sub.to_csv(splits_path / f"{split_name}.csv", index=False)

    speaker_lists = {
        split_name: sorted(df.loc[df["split"] == split_name, "speaker_id"].unique().tolist())
        for split_name in ("train", "val", "test")
    }
    full_summary = {
        "seed": seed,
        "val_speaker_fraction": val_speaker_fraction,
        "splits": summary,
        "speaker_ids": speaker_lists,
    }
    (metadata_path / "split_summary.json").write_text(json.dumps(full_summary, indent=2), encoding="utf-8")
    return df, full_summary
