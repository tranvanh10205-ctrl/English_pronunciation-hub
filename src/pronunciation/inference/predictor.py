"""End-to-end pronunciation inference engine supporting Stage 2 (Wav2Vec2+TS-TCC) and acoustic models."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import torch

from pronunciation.asr import AlignmentResult, Wav2Vec2Aligner
from pronunciation.evaluation.metrics import PRIMARY_TARGETS
from pronunciation.inference.quality import inspect_audio_quality
from pronunciation.inference.rubric import interpret_scores
from pronunciation.models import (
    build_cnn_bigru_from_configs,
    build_model_from_configs,
    build_w2v2_fusion_from_configs,
)
from pronunciation.preprocessing.audio import load_and_validate_audio
from pronunciation.preprocessing.features import (
    ChannelStandardizer,
    EnrichedAcousticExtractor,
    LogMelExtractor,
    pad_or_truncate,
)
from pronunciation.utils.config import load_project_configs
from pronunciation.utils.device import resolve_device


class PronunciationPredictor:
    """Reusable predictor wrapping preprocessing, alignment, neural checkpoint, and rubric."""

    def __init__(
        self,
        project_root: str | Path,
        run_name: str = "stage2_w2v2_tstcc_finetune",
        device: str = "cuda",
        require_cuda: bool = True,
    ) -> None:
        self.project_root = Path(project_root)
        self.run_name = run_name
        self.device = resolve_device(device, require_cuda=require_cuda)

        ckpt_dir = self.project_root / "experiments" / "checkpoints" / run_name
        ckpt_path = ckpt_dir / "ckp_best.pt"
        if not ckpt_path.exists():
            raise FileNotFoundError(f"Checkpoint not found: {ckpt_path}")

        run_cfg_path = ckpt_dir / "run_config.json"
        base_cfg = load_project_configs(self.project_root / "configs")
        self.arch = "ts_tcc"
        if run_cfg_path.exists():
            run_meta = json.loads(run_cfg_path.read_text(encoding="utf-8"))
            self.arch = str(run_meta.get("arch", "ts_tcc"))
            if isinstance(run_meta.get("configs"), dict):
                self.cfg = run_meta["configs"]
            else:
                self.cfg = base_cfg
        else:
            self.cfg = base_cfg

        if self.arch == "w2v2_fusion":
            self.model: torch.nn.Module = build_w2v2_fusion_from_configs(self.cfg).to(self.device)
        elif self.arch == "cnn_bigru":
            self.model = build_cnn_bigru_from_configs(self.cfg).to(self.device)
        else:
            self.model = build_model_from_configs(self.cfg).to(self.device)

        ckpt = torch.load(ckpt_path, map_location=self.device, weights_only=False)
        self.model.load_state_dict(ckpt["model_state_dict"])
        self.model.eval()

        meta_dir = self.project_root / "data" / "metadata"
        self.aligner: Wav2Vec2Aligner | None = None
        self.align_mean: torch.Tensor | None = None
        self.align_std: torch.Tensor | None = None
        self.extractor: LogMelExtractor | None = None

        if self.arch == "w2v2_fusion":
            self.aligner = Wav2Vec2Aligner(self.project_root / "data" / "cache" / "torch_hub", self.device)
            self.standardizer = ChannelStandardizer.load(meta_dir / "stage2_w2v_norm_stats.json")
            align_stats = json.loads((meta_dir / "stage2_align_norm_stats.json").read_text(encoding="utf-8"))
            self.align_mean = torch.tensor(align_stats["mean"], dtype=torch.float32)
            self.align_std = torch.tensor(align_stats["std"], dtype=torch.float32).clamp(min=1e-6)
            self.max_frames = 500
        else:
            feat_type = str(self.cfg["preprocessing"].get("feature_type", "log_mel"))
            if feat_type == "enriched_mel":
                self.extractor = EnrichedAcousticExtractor(self.cfg["preprocessing"])
                self.standardizer = ChannelStandardizer.load(meta_dir / "feature_norm_stats_v2.json")
            else:
                self.extractor = LogMelExtractor(self.cfg["preprocessing"])
                self.standardizer = ChannelStandardizer.load(meta_dir / "feature_norm_stats.json")
            self.max_frames = int(self.cfg["preprocessing"]["max_frames"])

    @staticmethod
    def _calibrate_completeness(neural_comp: float, align_res: AlignmentResult | None, has_ref: bool) -> float:
        """Combine neural completeness with explicit CTC word-coverage / confidence when ref text exists."""
        raw_clamped = max(0.0, min(10.0, neural_comp))
        if not has_ref or align_res is None or not align_res.word_alignments:
            return raw_clamped
        n_words = len(align_res.word_alignments)
        good_or_unclear = sum(1 for w in align_res.word_alignments if w.mean_prob >= 0.30)
        ctc_ratio = good_or_unclear / max(1, n_words)
        # Blend CTC word-presence ratio with LCS word coverage so omitted words reduce completeness directly
        ctc_comp = 10.0 * (0.7 * ctc_ratio + 0.3 * align_res.word_coverage)
        if good_or_unclear == n_words and align_res.mean_token_log_prob > -1.5:
            return max(ctc_comp, min(10.0, round(raw_clamped, 2)))
        return max(0.0, min(10.0, ctc_comp))

    @torch.no_grad()
    def predict(
        self,
        audio_path: str | Path,
        reference_text: str | None = None,
        reference_source: str = "user",
    ) -> dict[str, Any]:
        """Run end-to-end validation, preprocessing, neural inference, and rubric formatting."""
        ref_clean = reference_text.strip() if reference_text else ""
        has_ref = bool(ref_clean)
        text_source = reference_source if has_ref else "none"

        # Load unnormalized waveform first for Quality Gate & Wav2Vec2
        raw_wf, raw_info = load_and_validate_audio(
            audio_path,
            target_sr=16000,
            mono=True,
            peak_normalize=False,
        )
        quality = inspect_audio_quality(
            raw_wf,
            sample_rate=16000,
            raw_peak=float(raw_info["raw_peak"]),
            raw_rms=float(raw_info["raw_rms"]),
        )

        align_res: AlignmentResult | None = None
        if self.arch == "w2v2_fusion":
            assert self.aligner is not None and self.align_mean is not None and self.align_std is not None
            hid, lp = self.aligner.extract_embeddings_and_emissions(raw_wf)
            align_res = self.aligner.align_and_score(lp, ref_clean if has_ref else None, raw_info["duration_sec"])
            framed, vlen, _, was_trunc = pad_or_truncate(hid.transpose(0, 1).cpu(), max_frames=self.max_frames)
            norm_feat = self.standardizer.transform(framed.float(), vlen)

            x = norm_feat.unsqueeze(0).to(self.device)
            mask = (torch.arange(self.max_frames, device=self.device) < vlen).unsqueeze(0)
            if has_ref:
                avec = torch.tensor(align_res.alignment_vector, dtype=torch.float32)
                norm_avec = ((avec - self.align_mean) / self.align_std).unsqueeze(0).to(self.device)
            else:
                norm_avec = torch.zeros((1, self.align_mean.numel()), device=self.device)
            preds_t, _, _ = self.model(x, valid_mask=mask, align_features=norm_avec)
        else:
            assert self.extractor is not None
            peak = float(raw_info["raw_peak"])
            wf_norm = raw_wf / peak if peak > 1e-8 else raw_wf
            spec = self.extractor.extract(wf_norm)
            framed, vlen, _, was_trunc = pad_or_truncate(spec, max_frames=self.max_frames)
            norm_feat = self.standardizer.transform(framed, vlen)

            x = norm_feat.unsqueeze(0).to(self.device)
            mask = (torch.arange(self.max_frames, device=self.device) < vlen).unsqueeze(0)
            preds_t, _, _ = self.model(x, valid_mask=mask)

        raw_preds = preds_t.squeeze(0).detach().cpu().tolist()
        clamped = {
            name: round(max(0.0, min(10.0, float(raw_preds[idx]))), 2)
            for idx, name in enumerate(PRIMARY_TARGETS)
        }
        raw_neural_comp = clamped["completeness"]
        clamped["completeness"] = round(
            self._calibrate_completeness(raw_neural_comp, align_res, has_ref=has_ref), 2
        )

        missing_words = (
            [w.word for w in align_res.word_alignments if w.status == "missing_or_weak"]
            if (has_ref and align_res is not None)
            else []
        )
        unclear_words = (
            [w.word for w in align_res.word_alignments if w.status == "unclear"]
            if (has_ref and align_res is not None)
            else []
        )
        rubric = interpret_scores(
            clamped,
            has_reference_text=has_ref,
            missing_words=missing_words,
            unclear_words=unclear_words,
        )

        asr_words = align_res.asr_transcript.split() if (align_res and align_res.asr_transcript) else []
        wpm = round(len(asr_words) * 60.0 / max(0.1, float(raw_info["duration_sec"])), 1) if align_res else None

        return {
            "model_run": self.run_name,
            "architecture": self.arch,
            "device": str(self.device),
            "has_reference_text": has_ref,
            "reference_text_source": text_source,
            "reference_text": ref_clean if has_ref else None,
            "asr_transcript": align_res.asr_transcript if align_res else None,
            "speaking_rate_wpm": wpm,
            "was_truncated": was_trunc,
            "scores": clamped,
            "raw_neural_completeness": raw_neural_comp,
            "assessment": rubric,
            "quality_gate": quality,
            "alignment": align_res.to_dict() if align_res is not None else None,
        }
