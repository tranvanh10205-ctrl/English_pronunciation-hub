"""Dataset manifest loading, speaker-disjoint splits, speech augmentations, and VN L1 curation."""

from .augmentations import PronunciationPreservingAugmenter, SpeechContrastiveAugmenter
from .dataset import SpeechFeatureDataset
from .splits import build_and_save_splits, load_official_records, make_speaker_disjoint_val_split
from .vietnamese_corpus import (
    L2_ARCTIC_VIETNAMESE_SPEAKERS,
    SyntheticIncompleteFeatureDataset,
    UtteranceRecord,
    assert_speaker_disjoint,
    filter_records_with_quality_gate,
    load_in_domain_vn_csv,
    save_manifest_json,
    scan_l2_arctic_vietnamese,
    scan_unlabeled_vn_audio_dir,
    synthesize_incomplete_waveform,
)

__all__ = [
    "SpeechContrastiveAugmenter",
    "PronunciationPreservingAugmenter",
    "SpeechFeatureDataset",
    "load_official_records",
    "make_speaker_disjoint_val_split",
    "build_and_save_splits",
    "L2_ARCTIC_VIETNAMESE_SPEAKERS",
    "UtteranceRecord",
    "SyntheticIncompleteFeatureDataset",
    "assert_speaker_disjoint",
    "scan_l2_arctic_vietnamese",
    "scan_unlabeled_vn_audio_dir",
    "load_in_domain_vn_csv",
    "filter_records_with_quality_gate",
    "synthesize_incomplete_waveform",
    "save_manifest_json",
]
