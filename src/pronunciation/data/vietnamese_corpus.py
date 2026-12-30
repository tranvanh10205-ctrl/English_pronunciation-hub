"""Phase 4 Vietnamese L1 Corpus Curator, Quality Filter, Speaker-Disjoint Gate & Synthetic Incomplete Data."""

from __future__ import annotations

import csv
import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Sequence

import numpy as np
import torch
from torch.utils.data import Dataset

from pronunciation.inference.quality import inspect_audio_quality
from pronunciation.preprocessing.audio import AudioLoadError, load_and_validate_audio


L2_ARCTIC_VIETNAMESE_SPEAKERS = ("HQTV", "PNV", "THV", "TLV")


@dataclass
class UtteranceRecord:
    """Standardized manifest entry for SpeechOcean762, L2-ARCTIC VN, EdAcc, or In-Domain VN."""

    utt_id: str
    speaker_id: str
    audio_path: str
    source: str  # e.g. 'l2_arctic_vn', 'edacc_vn', 'in_domain_vn', 'synthetic_incomplete'
    reference_text: str | None = None
    accuracy: float | None = None
    fluency: float | None = None
    completeness: float | None = None
    prosodic: float | None = None
    duration_sec: float | None = None
    active_speech_ratio: float | None = None
    consent_ssl: bool = True

    def has_full_labels(self) -> bool:
        return all(
            v is not None for v in (self.accuracy, self.fluency, self.completeness, self.prosodic)
        )


def assert_speaker_disjoint(splits: dict[str, Sequence[str]]) -> None:
    """Enforce zero speaker overlap across train / val / test / vn_test splits."""
    names = list(splits.keys())
    speaker_sets = {name: set(splits[name]) for name in names}
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            a, b = names[i], names[j]
            overlap = speaker_sets[a] & speaker_sets[b]
            if overlap:
                sample = sorted(overlap)[:5]
                raise ValueError(
                    f"Speaker leakage detected between '{a}' and '{b}' "
                    f"({len(overlap)} shared speakers, e.g. {sample})."
                )


def scan_l2_arctic_vietnamese(
    l2_arctic_root: str | Path,
    speakers: Sequence[str] = L2_ARCTIC_VIETNAMESE_SPEAKERS,
) -> list[UtteranceRecord]:
    """Discover Vietnamese L1 speakers (HQTV, PNV, THV, TLV) in an L2-ARCTIC directory."""
    root = Path(l2_arctic_root)
    records: list[UtteranceRecord] = []
    for spk in speakers:
        spk_dir = root / spk
        wav_dir = spk_dir / "wav"
        txt_dir = spk_dir / "transcript"
        if not wav_dir.exists():
            continue
        for wav_path in sorted(wav_dir.glob("*.wav")):
            stem = wav_path.stem
            txt_path = txt_dir / f"{stem}.txt"
            ref_text = txt_path.read_text(encoding="utf-8").strip() if txt_path.exists() else None
            records.append(
                UtteranceRecord(
                    utt_id=f"l2arctic_{spk}_{stem}",
                    speaker_id=f"l2arctic_{spk}",
                    audio_path=str(wav_path),
                    source="l2_arctic_vn",
                    reference_text=ref_text,
                )
            )
    return records


def scan_unlabeled_vn_audio_dir(
    audio_root: str | Path,
    source_name: str = "edacc_vn",
) -> list[UtteranceRecord]:
    """Discover unlabeled English-by-Vietnamese recordings (EdAcc / Speech Accent Archive / Common Voice)."""
    root = Path(audio_root)
    if not root.exists():
        return []
    records: list[UtteranceRecord] = []
    exts = {".wav", ".flac", ".mp3", ".ogg"}
    for path in sorted(root.rglob("*")):
        if path.suffix.lower() not in exts or not path.is_file():
            continue
        rel = path.relative_to(root)
        spk = rel.parts[0] if len(rel.parts) > 1 else path.stem.split("_")[0]
        records.append(
            UtteranceRecord(
                utt_id=f"{source_name}_{path.stem}",
                speaker_id=f"{source_name}_{spk}",
                audio_path=str(path),
                source=source_name,
            )
        )
    return records


def load_in_domain_vn_csv(csv_path: str | Path) -> list[UtteranceRecord]:
    """Load human-scored Vietnamese calibration CSV (utt_id,speaker_id,audio_path,reference_text,accuracy,fluency,completeness,prosodic)."""
    path = Path(csv_path)
    records: list[UtteranceRecord] = []
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            if str(row.get("consent_ssl", "true")).strip().lower() in {"0", "false", "no"}:
                continue
            def _opt_float(key: str) -> float | None:
                raw = (row.get(key) or "").strip()
                return float(raw) if raw else None

            records.append(
                UtteranceRecord(
                    utt_id=str(row["utt_id"]).strip(),
                    speaker_id=str(row["speaker_id"]).strip(),
                    audio_path=str(row["audio_path"]).strip(),
                    source=str(row.get("source") or "in_domain_vn").strip(),
                    reference_text=(row.get("reference_text") or "").strip() or None,
                    accuracy=_opt_float("accuracy"),
                    fluency=_opt_float("fluency"),
                    completeness=_opt_float("completeness"),
                    prosodic=_opt_float("prosodic"),
                )
            )
    return records


def filter_records_with_quality_gate(
    records: Sequence[UtteranceRecord],
    min_active_speech_ratio: float = 0.25,
    max_clip_frac: float = 0.01,
    min_duration_sec: float = 0.5,
    max_duration_sec: float = 30.0,
) -> tuple[list[UtteranceRecord], list[dict[str, Any]]]:
    """Run Audio Quality Gate on candidate Vietnamese audio files before SSL / fine-tuning."""
    accepted: list[UtteranceRecord] = []
    rejected: list[dict[str, Any]] = []

    for rec in records:
        try:
            wf, info = load_and_validate_audio(
                rec.audio_path,
                target_sr=16000,
                mono=True,
                peak_normalize=False,
            )
            dur = float(info["duration_sec"])
            q = inspect_audio_quality(
                wf,
                sample_rate=16000,
                raw_peak=float(info["raw_peak"]),
                raw_rms=float(info["raw_rms"]),
            )
            active_ratio = float(q.get("active_speech_ratio", 0.0))
            clip_frac = float(q.get("clip_frac", 0.0))

            reasons: list[str] = []
            if dur < min_duration_sec or dur > max_duration_sec:
                reasons.append(f"duration_out_of_range({dur:.2f}s)")
            if active_ratio < min_active_speech_ratio:
                reasons.append(f"low_active_speech({active_ratio:.2f})")
            if clip_frac > max_clip_frac:
                reasons.append(f"high_clipping({clip_frac:.4f})")

            if reasons:
                rejected.append({"utt_id": rec.utt_id, "reasons": reasons})
            else:
                rec.duration_sec = round(dur, 3)
                rec.active_speech_ratio = round(active_ratio, 3)
                accepted.append(rec)
        except (AudioLoadError, FileNotFoundError, OSError) as exc:
            rejected.append({"utt_id": rec.utt_id, "reasons": [str(exc)]})

    return accepted, rejected


def synthesize_incomplete_waveform(
    waveform: torch.Tensor,
    sample_rate: int = 16000,
    keep_ratio: float = 0.65,
    mode: str = "suffix_drop",
    fade_ms: float = 10.0,
) -> tuple[torch.Tensor, float]:
    """Create a synthetic incomplete recording by cleanly dropping words/segments with smooth cross-fade.

    Returns ``(incomplete_waveform, completeness_target_0_to_10)``.
    """
    wf = waveform.detach().cpu().float().flatten()
    n = int(wf.numel())
    keep_ratio = float(max(0.25, min(0.90, keep_ratio)))
    fade_n = max(1, int(round(sample_rate * fade_ms / 1000.0)))

    if mode == "middle_drop":
        drop_n = int(round(n * (1.0 - keep_ratio)))
        cut_start = max(fade_n, int(round(n * 0.30)))
        cut_end = min(n - fade_n, cut_start + drop_n)
        left = wf[:cut_start].clone()
        right = wf[cut_end:].clone()
        f = min(fade_n, left.numel(), right.numel())
        if f > 1:
            ramp = torch.linspace(1.0, 0.0, steps=f)
            left[-f:] *= ramp
            right[:f] *= 1.0 - ramp
        out = torch.cat([left, right], dim=0)
    else:
        keep_n = max(fade_n * 2, int(round(n * keep_ratio)))
        out = wf[:keep_n].clone()
        f = min(fade_n, out.numel())
        if f > 1:
            out[-f:] *= torch.linspace(1.0, 0.0, steps=f)

    actual_keep = float(out.numel()) / float(max(1, n))
    completeness_score = round(max(0.0, min(10.0, 10.0 * actual_keep)), 2)
    return out, completeness_score


class SyntheticIncompleteFeatureDataset(Dataset):
    """Wraps a cached Stage 2 ``SpeechFeatureDataset`` with on-the-fly Synthetic Incomplete samples.

    Addresses the 99.5% completeness=10.0 skew in SpeechOcean762 by synthesizing realistic
    15%-60% omitted-word examples (updating both valid feature frames, alignment coverage
    statistics, and the ground-truth completeness target to ``10.0 * keep_ratio``).
    """

    def __init__(
        self,
        base_dataset: Dataset,
        incomplete_fraction: float = 0.25,
        min_drop_frac: float = 0.15,
        max_drop_frac: float = 0.60,
        seed: int = 42,
    ) -> None:
        super().__init__()
        self.base = base_dataset
        self.base_len = len(base_dataset)  # type: ignore[arg-type]
        self.extra_len = max(0, int(round(self.base_len * float(incomplete_fraction))))
        self.min_drop_frac = float(min_drop_frac)
        self.max_drop_frac = float(max_drop_frac)
        self.seed = int(seed)

        rng = np.random.default_rng(self.seed)
        self.extra_source_indices = (
            rng.choice(self.base_len, size=self.extra_len, replace=(self.extra_len > self.base_len)).tolist()
            if self.extra_len > 0
            else []
        )
        self.extra_drop_fracs = (
            rng.uniform(self.min_drop_frac, self.max_drop_frac, size=self.extra_len).tolist()
            if self.extra_len > 0
            else []
        )
        self.extra_modes = (
            (rng.random(size=self.extra_len) < 0.65).tolist() if self.extra_len > 0 else []
        )

    def __len__(self) -> int:
        return self.base_len + self.extra_len

    def __getitem__(self, index: int) -> dict[str, Any]:
        if index < self.base_len:
            return self.base[index]

        extra_i = index - self.base_len
        src_idx = self.extra_source_indices[extra_i]
        drop_frac = float(self.extra_drop_fracs[extra_i])
        is_suffix = bool(self.extra_modes[extra_i])

        item = dict(self.base[src_idx])
        feats = item["features"].clone()  # (C, T)
        max_t = int(feats.shape[1])
        vlen = int(max(6, min(int(item["valid_length"]), max_t)))

        drop_len = max(2, min(vlen - 3, int(round(vlen * drop_frac))))
        if is_suffix:
            kept = feats[:, : vlen - drop_len]
        else:
            cut_start = max(1, (vlen - drop_len) // 2)
            kept = torch.cat([feats[:, :cut_start], feats[:, cut_start + drop_len : vlen]], dim=1)

        new_vlen = int(kept.shape[1])
        new_feats = torch.zeros_like(feats)
        new_feats[:, :new_vlen] = kept
        keep_ratio = float(new_vlen) / float(max(1, vlen))

        new_mask = torch.arange(max_t, dtype=torch.long) < new_vlen
        new_targets = item["targets"].clone()
        # Index 2 is `completeness` in PRIMARY_TARGETS = (accuracy, fluency, completeness, prosodic)
        orig_comp = float(new_targets[2].item())
        new_targets[2] = round(max(0.0, min(10.0, orig_comp * keep_ratio)), 2)

        item["features"] = new_feats
        item["valid_mask"] = new_mask
        item["valid_length"] = torch.tensor(new_vlen, dtype=torch.long)
        item["targets"] = new_targets
        item["utt_id"] = f"{item['utt_id']}_syninc_{extra_i}"

        # Adjust normalized alignment vector gently to reflect dropped words/frames
        # (in Stage 2 alignment stats, lower word coverage / higher missing ratio shifts negatively)
        if "align_features" in item and item["align_features"] is not None:
            avec = item["align_features"].clone()
            # Shift coverage/duration/presence coordinates proportionally to drop_frac
            drop_penalty = float(1.0 - keep_ratio) * 3.5
            if avec.numel() >= 4:
                avec[0] = avec[0] - drop_penalty  # word_coverage
                avec[1] = avec[1] - drop_penalty * 0.6  # mean_word_prob
                avec[2] = avec[2] - drop_penalty * 0.5  # min_word_prob
                avec[3] = avec[3] + drop_penalty  # missing_word_ratio
            item["align_features"] = avec

        return item


def save_manifest_json(records: Sequence[UtteranceRecord], out_path: str | Path) -> None:
    p = Path(out_path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps([asdict(r) for r in records], indent=2, ensure_ascii=False), encoding="utf-8")
