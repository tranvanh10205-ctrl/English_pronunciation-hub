"""Voice-Activity-guided audio chunking for long recordings (e.g., IELTS Part 2)."""

from __future__ import annotations

from dataclasses import dataclass

import torch


@dataclass(frozen=True)
class AudioChunk:
    """A contiguous slice of a 1D waveform with original timestamps."""

    waveform: torch.Tensor
    start_sec: float
    end_sec: float

    @property
    def duration_sec(self) -> float:
        return round(self.end_sec - self.start_sec, 3)


def _compute_frame_rms(waveform: torch.Tensor, frame_samples: int) -> torch.Tensor:
    """Compute non-overlapping frame RMS energies along a 1D waveform."""
    num_frames = max(1, waveform.numel() // frame_samples)
    trimmed = waveform[: num_frames * frame_samples].reshape(num_frames, frame_samples)
    return torch.sqrt(torch.mean(trimmed.pow(2), dim=1) + 1e-12)


def split_waveform_vad(
    waveform: torch.Tensor,
    sample_rate: int = 16000,
    max_chunk_sec: float = 10.0,
    min_chunk_sec: float = 1.5,
    pause_ms: int = 200,
    frame_ms: int = 20,
    silence_rms_ratio: float = 0.25,
) -> list[AudioChunk]:
    """Split a long waveform (> max_chunk_sec) at low-energy pauses (>= pause_ms).

    Short waveforms (<= max_chunk_sec) are returned unchanged as a single chunk.
    For longer waveforms, each cut point is chosen inside a pause of at least
    ``pause_ms`` (or, if no quiet pause exists, at the lowest-RMS energy valley)
    within ``[min_chunk_sec, max_chunk_sec]`` from the current cursor.
    """
    wf = waveform.detach().cpu().float()
    if wf.ndim == 2:
        wf = wf.mean(dim=0)
    elif wf.ndim != 1:
        raise ValueError(f"Expected 1D or 2D waveform tensor, got shape {tuple(wf.shape)}")

    total_samples = int(wf.numel())
    if total_samples == 0:
        raise ValueError("Cannot chunk an empty waveform.")
    if max_chunk_sec <= 0 or min_chunk_sec <= 0 or min_chunk_sec >= max_chunk_sec:
        raise ValueError("Require 0 < min_chunk_sec < max_chunk_sec.")

    total_sec = total_samples / float(sample_rate)
    if total_sec <= max_chunk_sec + 1e-6:
        return [AudioChunk(waveform=wf, start_sec=0.0, end_sec=round(total_sec, 3))]

    frame_samples = max(1, int(round(sample_rate * frame_ms / 1000.0)))
    rms = _compute_frame_rms(wf, frame_samples)
    num_frames = int(rms.numel())

    # Adaptive silence threshold based on active speech energy
    positive_rms = rms[rms > 1e-5]
    if positive_rms.numel() > 0:
        active_ref = float(torch.quantile(positive_rms, 0.70).item())
        silence_thresh = max(1e-4, active_ref * silence_rms_ratio)
    else:
        silence_thresh = 1e-4

    pause_frames = max(1, int(round(pause_ms / float(frame_ms))))
    max_chunk_frames = max(2, int(max_chunk_sec * 1000.0 // frame_ms))
    min_chunk_frames = max(1, int(min_chunk_sec * 1000.0 // frame_ms))
    preferred_start_frames = max(min_chunk_frames, int(round(max_chunk_frames * 0.45)))

    chunks: list[AudioChunk] = []
    start_sample = 0

    while start_sample < total_samples:
        remaining_samples = total_samples - start_sample
        remaining_sec = remaining_samples / float(sample_rate)
        if remaining_sec <= max_chunk_sec + 1e-6:
            chunks.append(
                AudioChunk(
                    waveform=wf[start_sample:total_samples],
                    start_sec=round(start_sample / float(sample_rate), 3),
                    end_sec=round(total_samples / float(sample_rate), 3),
                )
            )
            break

        cur_frame = start_sample // frame_samples
        lo_frame = min(num_frames - 1, cur_frame + min_chunk_frames)
        pref_lo_frame = min(num_frames - 1, cur_frame + preferred_start_frames)
        hi_frame = min(num_frames - 1, cur_frame + max_chunk_frames)

        # Avoid leaving a tiny tail shorter than min_chunk_sec when possible
        total_frames_left = num_frames - cur_frame
        if total_frames_left - (hi_frame - cur_frame) < min_chunk_frames and total_frames_left > 2 * min_chunk_frames:
            hi_frame = max(lo_frame, num_frames - min_chunk_frames)

        # Find pauses (>= pause_frames consecutive frames <= silence_thresh) in [lo_frame, hi_frame]
        cut_frame: int | None = None
        for search_lo in (pref_lo_frame, lo_frame):
            if search_lo > hi_frame:
                continue
            quiet = (rms[search_lo : hi_frame + 1] <= silence_thresh).tolist()
            # Scan backwards from hi_frame to prefer longer chunks near max_chunk_sec
            run_len = 0
            best_mid: int | None = None
            for offset in range(len(quiet) - 1, -1, -1):
                if quiet[offset]:
                    run_len += 1
                    if run_len >= pause_frames:
                        # Continue measuring full pause run to cut cleanly at its midpoint
                        run_start = offset
                        while run_start > 0 and quiet[run_start - 1]:
                            run_start -= 1
                        run_end = offset + run_len - 1
                        best_mid = search_lo + (run_start + run_end) // 2
                        break
                else:
                    run_len = 0
            if best_mid is not None:
                cut_frame = best_mid
                break

        # Fallback: cut at the lowest-RMS energy valley in [pref_lo_frame, hi_frame]
        if cut_frame is None:
            valley_lo = pref_lo_frame if pref_lo_frame <= hi_frame else lo_frame
            window = rms[valley_lo : hi_frame + 1]
            cut_frame = valley_lo + int(torch.argmin(window).item())

        end_sample = min(total_samples, max(start_sample + frame_samples, (cut_frame + 1) * frame_samples))
        if end_sample - start_sample > int(round(max_chunk_sec * sample_rate)):
            end_sample = start_sample + int(round(max_chunk_sec * sample_rate))

        chunks.append(
            AudioChunk(
                waveform=wf[start_sample:end_sample],
                start_sec=round(start_sample / float(sample_rate), 3),
                end_sec=round(end_sample / float(sample_rate), 3),
            )
        )
        start_sample = end_sample

    return chunks
