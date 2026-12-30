"""Wav2Vec2 ASR transcription, CTC forced alignment, and word-level pronunciation scoring."""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Sequence

import torch
import torch.nn.functional as F
import torchaudio


def edit_distance(seq_a: Sequence[str], seq_b: Sequence[str]) -> int:
    """Compute Levenshtein edit distance between two token sequences."""
    la, lb = len(seq_a), len(seq_b)
    if la == 0:
        return lb
    if lb == 0:
        return la
    dp = list(range(lb + 1))
    for i in range(1, la + 1):
        prev = dp[0]
        dp[0] = i
        ai = seq_a[i - 1]
        for j in range(1, lb + 1):
            cur = dp[j]
            if ai == seq_b[j - 1]:
                dp[j] = prev
            else:
                dp[j] = 1 + min(prev, dp[j], dp[j - 1])
            prev = cur
    return dp[lb]


def lcs_length(seq_a: Sequence[str], seq_b: Sequence[str]) -> int:
    """Compute Longest Common Subsequence length between two token sequences."""
    la, lb = len(seq_a), len(seq_b)
    if la == 0 or lb == 0:
        return 0
    dp = [0] * (lb + 1)
    for i in range(1, la + 1):
        prev = 0
        ai = seq_a[i - 1]
        for j in range(1, lb + 1):
            cur = dp[j]
            dp[j] = prev + 1 if ai == seq_b[j - 1] else max(dp[j], dp[j - 1])
            prev = cur
    return dp[lb]


@dataclass
class WordAlignment:
    word: str
    start_sec: float
    end_sec: float
    mean_prob: float
    min_prob: float
    log_prob: float
    status: str


@dataclass
class AlignmentResult:
    asr_transcript: str
    reference_normalized: str
    wer: float
    cer: float
    word_coverage: float
    mean_token_log_prob: float
    word_alignments: list[WordAlignment]
    alignment_vector: list[float]

    def to_dict(self) -> dict[str, Any]:
        return {
            "asr_transcript": self.asr_transcript,
            "reference_normalized": self.reference_normalized,
            "wer": self.wer,
            "cer": self.cer,
            "word_coverage": self.word_coverage,
            "mean_token_log_prob": self.mean_token_log_prob,
            "word_alignments": [asdict(w) for w in self.word_alignments],
            "alignment_vector": self.alignment_vector,
        }


class Wav2Vec2Aligner:
    """Single-pass Wav2Vec2 encoder + CTC greedy ASR + forced alignment."""

    def __init__(self, torch_hub_dir: str | Path, device: torch.device) -> None:
        self.device = device
        torch.hub.set_dir(str(Path(torch_hub_dir)))
        bundle = torchaudio.pipelines.WAV2VEC2_ASR_BASE_960H
        self.sample_rate = bundle.sample_rate  # 16000
        self.labels = bundle.get_labels()
        self.label_to_id = {c: i for i, c in enumerate(self.labels)}
        self.blank_id = 0  # '-'
        self.space_id = self.label_to_id["|"]

        self.model = bundle.get_model().to(device)
        self.model.eval()
        self.frame_duration_sec = 0.02  # 50 Hz stride (320 samples @ 16 kHz)

    def normalize_text(self, text: str) -> str:
        cleaned = re.sub(r"[^A-Z'\s]", " ", text.upper())
        cleaned = re.sub(r"\s+", " ", cleaned).strip()
        return cleaned

    def greedy_ctc_decode(self, emission_ids: torch.Tensor) -> str:
        tokens = torch.unique_consecutive(emission_ids).tolist()
        chars = [
            " " if tid == self.space_id else self.labels[tid]
            for tid in tokens
            if tid != self.blank_id and 0 <= tid < len(self.labels)
        ]
        return re.sub(r"\s+", " ", "".join(chars)).strip()

    @torch.no_grad()
    def extract_embeddings_and_emissions(
        self, waveform_1d: torch.Tensor
    ) -> tuple[torch.Tensor, torch.Tensor]:
        """Return ``(hidden_50hz [T, 768], log_probs [T, 29])`` in one pass."""
        if waveform_1d.ndim != 1:
            raise ValueError(f"Expected 1D waveform, got {tuple(waveform_1d.shape)}")
        wf = waveform_1d.unsqueeze(0).to(self.device)
        # Normalize waveform zero-mean unit-var per wav2vec2 convention
        wf = (wf - wf.mean(dim=-1, keepdim=True)) / (wf.std(dim=-1, keepdim=True) + 1e-7)
        feats, _ = self.model.extract_features(wf)
        hidden = feats[-1]  # (1, T, 768)
        if self.model.aux is None:
            raise RuntimeError("Expected WAV2VEC2_ASR_BASE_960H model to include aux CTC head")
        logits = self.model.aux(hidden)
        log_probs = F.log_softmax(logits, dim=-1)
        return hidden.squeeze(0), log_probs.squeeze(0)

    def align_and_score(
        self,
        log_probs: torch.Tensor,
        reference_text: str | None,
        duration_sec: float,
    ) -> AlignmentResult:
        """Decode ASR transcript and optionally force-align against ``reference_text``."""
        pred_ids = torch.argmax(log_probs, dim=-1)
        asr_text = self.greedy_ctc_decode(pred_ids)
        asr_words = asr_text.split() if asr_text else []
        safe_dur = max(0.1, float(duration_sec))

        if not reference_text or not self.normalize_text(reference_text):
            wpm_rate = len(asr_words) / safe_dur
            vec = [0.0, 0.0, 1.0, float(len(asr_words)), float(len(asr_words)), 0.0, 1.0, 1.0, 0.0, 0.0, safe_dur, wpm_rate]
            return AlignmentResult(
                asr_transcript=asr_text,
                reference_normalized="",
                wer=0.0,
                cer=0.0,
                word_coverage=1.0,
                mean_token_log_prob=0.0,
                word_alignments=[],
                alignment_vector=vec,
            )

        ref_norm = self.normalize_text(reference_text)
        ref_words = ref_norm.split()
        wer = min(2.0, edit_distance(ref_words, asr_words) / max(1, len(ref_words)))
        cer = min(2.0, edit_distance(list(ref_norm), list(asr_text)) / max(1, len(ref_norm)))

        # Reference word coverage via LCS (unaffected by extra inserted ASR tokens)
        matched = lcs_length(ref_words, asr_words)
        word_coverage = max(0.0, min(1.0, matched / max(1, len(ref_words))))

        # Forced CTC alignment requires T >= len(targets)
        token_ids: list[int] = []
        word_char_ranges: list[tuple[str, int, int]] = []
        for w_idx, word in enumerate(ref_words):
            start_pos = len(token_ids)
            for ch in word:
                if ch in self.label_to_id:
                    token_ids.append(self.label_to_id[ch])
            end_pos = len(token_ids)
            if end_pos > start_pos:
                word_char_ranges.append((word, start_pos, end_pos))
            if w_idx < len(ref_words) - 1:
                token_ids.append(self.space_id)

        word_alignments: list[WordAlignment] = []
        mean_tok_lp = -5.0

        if token_ids and log_probs.shape[0] >= len(token_ids):
            targets = torch.tensor([token_ids], dtype=torch.int32, device=log_probs.device)
            aligned_tokens, scores = torchaudio.functional.forced_align(
                log_probs.unsqueeze(0), targets, blank=self.blank_id
            )
            aligned_seq = aligned_tokens.squeeze(0)
            frame_lps = scores.squeeze(0)
            non_blank_mask = aligned_seq != self.blank_id
            if non_blank_mask.any():
                mean_tok_lp = float(frame_lps[non_blank_mask].mean().item())

            token_spans = torchaudio.functional.merge_tokens(aligned_seq, frame_lps.exp())
            # Map non-space spans back to words
            non_space_spans = [sp for sp in token_spans if sp.token != self.space_id]
            cursor = 0
            for word, s_pos, e_pos in word_char_ranges:
                n_chars = e_pos - s_pos
                w_spans = non_space_spans[cursor : cursor + n_chars]
                cursor += n_chars
                if not w_spans:
                    word_alignments.append(
                        WordAlignment(word, 0.0, 0.0, 0.0, 0.0, -5.0, "missing_or_weak")
                    )
                    continue
                probs = [float(sp.score) for sp in w_spans]
                mean_p = float(sum(probs) / len(probs))
                min_p = float(min(probs))
                t0 = round(float(w_spans[0].start) * self.frame_duration_sec, 3)
                t1 = round(float(w_spans[-1].end) * self.frame_duration_sec, 3)
                lp = float(torch.log(torch.tensor(max(mean_p, 1e-6))).item())
                if mean_p >= 0.65:
                    status = "good"
                elif mean_p >= 0.35:
                    status = "unclear"
                else:
                    status = "missing_or_weak"
                word_alignments.append(WordAlignment(word, t0, t1, round(mean_p, 4), round(min_p, 4), round(lp, 4), status))
        else:
            for word, _, _ in word_char_ranges:
                word_alignments.append(WordAlignment(word, 0.0, 0.0, 0.0, 0.0, -5.0, "missing_or_weak"))

        if word_alignments:
            w_probs = [w.mean_prob for w in word_alignments]
            min_wp = min(w_probs)
            mean_wp = sum(w_probs) / len(w_probs)
            frac_lt_05 = sum(1 for p in w_probs if p < 0.5) / len(w_probs)
            frac_lt_03 = sum(1 for p in w_probs if p < 0.3) / len(w_probs)
        else:
            min_wp, mean_wp, frac_lt_05, frac_lt_03 = 0.0, 0.0, 1.0, 1.0

        vec = [
            round(float(wer), 6),
            round(float(cer), 6),
            round(float(word_coverage), 6),
            float(len(ref_words)),
            float(len(asr_words)),
            round(float(mean_tok_lp), 6),
            round(float(min_wp), 6),
            round(float(mean_wp), 6),
            round(float(frac_lt_05), 6),
            round(float(frac_lt_03), 6),
            round(safe_dur, 6),
            round(float(len(asr_words) / safe_dur), 6),
        ]
        return AlignmentResult(
            asr_transcript=asr_text,
            reference_normalized=ref_norm,
            wer=round(float(wer), 6),
            cer=round(float(cer), 6),
            word_coverage=round(float(word_coverage), 6),
            mean_token_log_prob=round(float(mean_tok_lp), 6),
            word_alignments=word_alignments,
            alignment_vector=vec,
        )
