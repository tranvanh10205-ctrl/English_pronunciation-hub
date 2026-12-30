"""Prepare Vietnamese L1 English datasets (L2-ARCTIC VN, EdAcc, In-Domain VN) for Phase 4 SSL & Domain Adaptation.

Enforces Audio Quality Gate (`active_speech_ratio >= 0.25`, `clip_frac <= 0.01`, `16 kHz Mono`),
strict speaker-disjoint splits (`assert_speaker_disjoint`), and optional Wav2Vec 2.0 `768-d` feature caching.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import torch

from pronunciation.asr import Wav2Vec2Aligner
from pronunciation.data.vietnamese_corpus import (
    UtteranceRecord,
    assert_speaker_disjoint,
    filter_records_with_quality_gate,
    load_in_domain_vn_csv,
    save_manifest_json,
    scan_l2_arctic_vietnamese,
    scan_unlabeled_vn_audio_dir,
)
from pronunciation.preprocessing.audio import load_and_validate_audio
from pronunciation.preprocessing.features import ChannelStandardizer, pad_or_truncate
from pronunciation.utils.device import resolve_device


def extract_w2v2_cache(
    records: list[UtteranceRecord],
    project_root: Path,
    out_pt: Path,
    device_name: str = "cuda",
    require_cuda: bool = False,
) -> dict[str, Any]:
    """Extract normalized 768-d Wav2Vec2 + 12-d CTC alignment caches compatible with SpeechFeatureDataset."""
    device = resolve_device(device_name, require_cuda=require_cuda)
    meta_dir = project_root / "data" / "metadata"
    standardizer = ChannelStandardizer.load(meta_dir / "stage2_w2v_norm_stats.json")
    align_stats = json.loads((meta_dir / "stage2_align_norm_stats.json").read_text(encoding="utf-8"))
    align_mean = torch.tensor(align_stats["mean"], dtype=torch.float32)
    align_std = torch.tensor(align_stats["std"], dtype=torch.float32).clamp(min=1e-6)

    aligner = Wav2Vec2Aligner(project_root / "data" / "cache" / "torch_hub", device)

    feats_list, vlens_list, targets_list, totals_list, align_list = [], [], [], [], []
    utt_ids, spk_ids = [], []

    for rec in records:
        wf, info = load_and_validate_audio(rec.audio_path, target_sr=16000, mono=True, peak_normalize=False)
        hid, lp = aligner.extract_embeddings_and_emissions(wf)
        ares = aligner.align_and_score(lp, rec.reference_text, float(info["duration_sec"]))
        framed, vlen, _, _ = pad_or_truncate(hid.transpose(0, 1).cpu(), max_frames=500)
        norm_feat = standardizer.transform(framed.float(), vlen).half()

        if rec.reference_text:
            avec = (torch.tensor(ares.alignment_vector, dtype=torch.float32) - align_mean) / align_std
        else:
            avec = torch.zeros_like(align_mean)

        tgt = torch.tensor(
            [
                float(rec.accuracy or 0.0),
                float(rec.fluency or 0.0),
                float(rec.completeness or 0.0),
                float(rec.prosodic or 0.0),
            ],
            dtype=torch.float32,
        )
        feats_list.append(norm_feat)
        vlens_list.append(int(vlen))
        targets_list.append(tgt)
        totals_list.append(float(tgt.mean().item()))
        align_list.append(avec)
        utt_ids.append(rec.utt_id)
        spk_ids.append(rec.speaker_id)

    payload = {
        "features": torch.stack(feats_list, dim=0),
        "valid_lengths": torch.tensor(vlens_list, dtype=torch.long),
        "targets": torch.stack(targets_list, dim=0),
        "totals": torch.tensor(totals_list, dtype=torch.float32),
        "align_features": torch.stack(align_list, dim=0),
        "utt_ids": utt_ids,
        "speaker_ids": spk_ids,
    }
    out_pt.parent.mkdir(parents=True, exist_ok=True)
    torch.save(payload, out_pt)
    return {"saved_path": str(out_pt), "num_utterances": len(utt_ids), "num_speakers": len(set(spk_ids))}


def main() -> None:
    parser = argparse.ArgumentParser(description="Curate and cache Vietnamese L1 datasets for Phase 4.")
    parser.add_argument("--l2-arctic-dir", type=Path, default=None, help="Path to L2-ARCTIC root (contains HQTV/PNV/THV/TLV).")
    parser.add_argument("--edacc-dir", type=Path, default=None, help="Path to EdAcc / unlabeled VN audio folder.")
    parser.add_argument("--vn-labeled-csv", type=Path, default=None, help="CSV with scored In-Domain VN utterances.")
    parser.add_argument("--vn-test-speakers", nargs="*", default=[], help="Speaker IDs reserved strictly for VN Test Set.")
    parser.add_argument("--out-dir", type=Path, default=Path("data/processed_phase4_vn"), help="Output manifest & cache dir.")
    parser.add_argument("--extract-features", action="store_true", help="Also extract 768-d Wav2Vec2 .pt caches.")
    parser.add_argument("--device", default="cuda", help="cuda or cpu.")
    args = parser.parse_args()

    project_root = Path(__file__).resolve().parents[1]
    unlabeled: list[UtteranceRecord] = []
    if args.l2_arctic_dir:
        unlabeled.extend(scan_l2_arctic_vietnamese(args.l2_arctic_dir))
    if args.edacc_dir:
        unlabeled.extend(scan_unlabeled_vn_audio_dir(args.edacc_dir, source_name="edacc_vn"))

    labeled: list[UtteranceRecord] = []
    if args.vn_labeled_csv:
        labeled.extend(load_in_domain_vn_csv(args.vn_labeled_csv))

    acc_unlabeled, rej_unlabeled = filter_records_with_quality_gate(unlabeled)
    acc_labeled, rej_labeled = filter_records_with_quality_gate(labeled)

    test_spk_set = set(args.vn_test_speakers)
    vn_train = [r for r in acc_labeled if r.speaker_id not in test_spk_set and r.has_full_labels()]
    vn_test = [r for r in acc_labeled if r.speaker_id in test_spk_set and r.has_full_labels()]

    # Enforce zero speaker overlap across SSL pool, VN Train, and VN Test
    assert_speaker_disjoint(
        {
            "vn_ssl": [r.speaker_id for r in acc_unlabeled],
            "vn_train": [r.speaker_id for r in vn_train],
            "vn_test": [r.speaker_id for r in vn_test],
        }
    )

    out_dir = project_root / args.out_dir if not args.out_dir.is_absolute() else args.out_dir
    save_manifest_json(acc_unlabeled, out_dir / "vn_ssl_manifest.json")
    save_manifest_json(vn_train, out_dir / "vn_train_manifest.json")
    save_manifest_json(vn_test, out_dir / "vn_test_manifest.json")

    summary: dict[str, Any] = {
        "vn_ssl_accepted": len(acc_unlabeled),
        "vn_ssl_rejected": len(rej_unlabeled),
        "vn_train_accepted": len(vn_train),
        "vn_test_accepted": len(vn_test),
        "vn_labeled_rejected": len(rej_labeled),
    }

    if args.extract_features:
        if acc_unlabeled:
            summary["ssl_cache"] = extract_w2v2_cache(
                acc_unlabeled, project_root, out_dir / "vn_ssl_features.pt", device_name=args.device
            )
        if vn_train:
            summary["vn_train_cache"] = extract_w2v2_cache(
                vn_train, project_root, out_dir / "vn_train_features.pt", device_name=args.device
            )
        if vn_test:
            summary["vn_test_cache"] = extract_w2v2_cache(
                vn_test, project_root, out_dir / "vn_test_features.pt", device_name=args.device
            )

    (out_dir / "curation_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
