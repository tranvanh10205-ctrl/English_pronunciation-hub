"""Streamlit Web Application for English Pronunciation Assessment."""

from __future__ import annotations

import tempfile
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import numpy as np
import streamlit as st

from pronunciation.inference import PronunciationPredictor, aggregate_session_results
from pronunciation.preprocessing.audio import AudioLoadError


PROJECT_ROOT = Path(__file__).resolve().parents[2]
MODEL_CHOICES = {
    "Stage 2: Wav2Vec2 + TS-TCC + CTC Alignment (Recommended)": "stage2_w2v2_tstcc_finetune",
    "Stage 2: Wav2Vec2 + BiGRU + CTC Alignment (Supervised)": "stage2_w2v2_supervised_fusion",
    "Stage 1: 163-ch Enriched Acoustic + BiGRU (Audio-Only)": "stage1_supervised_bigru_cccmse",
    "Phase 7: 80-ch Log-Mel TS-TCC Fine-Tune (MSE)": "tstcc_finetune_mse",
}

st.set_page_config(page_title="English Pronunciation Assessment", layout="wide")


@st.cache_resource
def load_cached_predictor(run_name: str) -> PronunciationPredictor:
    return PronunciationPredictor(project_root=PROJECT_ROOT, run_name=run_name, device="cuda", require_cuda=False)


def _render_score_chart(scores: dict[str, float]) -> None:
    labels = ["Accuracy", "Fluency", "Completeness", "Prosody"]
    vals = [scores["accuracy"], scores["fluency"], scores["completeness"], scores["prosodic"]]
    colors = ["#2b6cb0", "#2f855a", "#d69e2e", "#805ad5"]

    fig, ax = plt.subplots(figsize=(6.2, 2.8))
    y_pos = np.arange(len(labels))
    bars = ax.barh(y_pos, vals, color=colors, height=0.55)
    ax.set_yticks(y_pos)
    ax.set_yticklabels(labels)
    ax.invert_yaxis()
    ax.set_xlim(0, 10.5)
    ax.set_xlabel("Score (0 – 10)")
    ax.grid(True, axis="x", alpha=0.25)
    for bar, v in zip(bars, vals):
        ax.text(min(10.1, v + 0.15), bar.get_y() + bar.get_height() / 2, f"{v:.2f}", va="center", fontsize=9)
    fig.tight_layout()
    st.pyplot(fig)
    plt.close(fig)


def _render_word_highlights(alignment: dict[str, Any]) -> None:
    words = alignment.get("word_alignments", [])
    if not words:
        return
    st.subheader("Word-by-Word Pronunciation & Completeness Alignment")
    badge_html = []
    palette = {
        "good": ("#c6f6d5", "#22543d", "Good"),
        "unclear": ("#feebc8", "#7b341e", "Unclear"),
        "missing_or_weak": ("#fed7d7", "#822727", "Missing/Weak"),
    }
    for w in words:
        bg, fg, tag = palette.get(w["status"], ("#edf2f7", "#1a202c", w["status"]))
        conf_pct = int(round(w["mean_prob"] * 100))
        badge_html.append(
            f"<span style='display:inline-block;background:{bg};color:{fg};padding:6px 10px;"
            f"margin:4px;border-radius:8px;font-weight:600;font-size:0.95rem;'>"
            f"{w['word']} <small style='font-weight:400'>({conf_pct}% · {tag} · {w['start_sec']:.2f}-{w['end_sec']:.2f}s)</small></span>"
        )
    st.markdown("".join(badge_html), unsafe_allow_html=True)


def _render_result(result: dict[str, Any]) -> None:
    qg = result["quality_gate"]
    if qg["warnings"]:
        for w in qg["warnings"]:
            st.warning(f"Audio Quality Gate: {w}")
    else:
        wpm_txt = f" · Speaking rate: {result['speaking_rate_wpm']} WPM" if result.get("speaking_rate_wpm") else ""
        st.success(
            f"Audio Quality Gate passed ({qg['duration_sec']}s · active speech {qg['active_speech_ratio']*100:.0f}%{wpm_txt})"
        )

    cards = result["assessment"]["criteria"]
    cols = st.columns(4)
    titles = [
        ("accuracy", "1. Accuracy"),
        ("fluency", "2. Fluency"),
        ("completeness", "3. Completeness"),
        ("prosodic", "4. Intonation & Prosody"),
    ]
    for col, (key, title) in zip(cols, titles):
        c = cards[key]
        with col:
            st.metric(label=title, value=f"{c['score']:.2f} / 10", delta=c["level"])
            st.progress(min(1.0, max(0.0, float(c["score"]) / 10.0)))
            st.caption(c["explanation"])

    ov = result["assessment"]["overall_summary"]
    left, right = st.columns([1.2, 1.0])
    with left:
        _render_score_chart(result["scores"])
    with right:
        st.info(f"**Overall Summary:** `{ov['derived_score']:.2f} / 10` ({ov['level']})\n\n_{ov['note']}_")
        if result.get("reference_text"):
            st.markdown(f"**Target Reference Text (`{result['reference_text_source']}`):** `{result['reference_text']}`")
        if result.get("asr_transcript") is not None:
            st.markdown(f"**ASR Recognized Speech (auto-decoded, not ground truth):** `{result['asr_transcript'] or '(empty)'}`")

    if result.get("alignment") and result.get("has_reference_text"):
        _render_word_highlights(result["alignment"])


def main() -> None:
    st.title("English Pronunciation Assessment System")
    st.caption("SpeechOcean762 · Adapted TS-TCC + Wav2Vec2 Forced Alignment")

    if "session_history" not in st.session_state:
        st.session_state["session_history"] = []

    with st.sidebar:
        st.header("Settings")
        model_label = st.selectbox("Model Checkpoint", list(MODEL_CHOICES.keys()))
        selected_run = MODEL_CHOICES[model_label]
        if st.button("Clear Multi-Sentence Session"):
            st.session_state["session_history"] = []

    tab_single, tab_session = st.tabs(["Single Utterance Assessment", "Multi-Sentence Session Profile"])

    with tab_single:
        ref_text = st.text_input(
            "Optional Target Reference Sentence (enter sentence for Guided Reading & Completeness alignment):",
            value="",
            placeholder="e.g. WE CALL IT BEAR",
        )
        c_up, c_mic = st.columns(2)
        with c_up:
            uploaded = st.file_uploader("Upload WAV recording", type=["wav"])
        with c_mic:
            recorded = st.audio_input("Or record directly from microphone")

        audio_source = recorded if recorded is not None else uploaded
        if audio_source is not None:
            raw_bytes = audio_source.getvalue()
            st.audio(raw_bytes, format="audio/wav")

            if st.button("Assess Pronunciation", type="primary"):
                with st.spinner("Running preprocessing, alignment, and neural inference..."):
                    tmp_path: Path | None = None
                    try:
                        with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as tmp:
                            tmp.write(raw_bytes)
                            tmp_path = Path(tmp.name)
                        predictor = load_cached_predictor(selected_run)
                        result = predictor.predict(tmp_path, reference_text=ref_text, reference_source="user")
                        st.session_state["session_history"].append(result)
                        _render_result(result)
                    except AudioLoadError as exc:
                        st.error(f"Invalid audio recording: {exc}")
                    finally:
                        if tmp_path is not None and tmp_path.exists():
                            tmp_path.unlink(missing_ok=True)

    with tab_session:
        hist = st.session_state["session_history"]
        if not hist:
            st.info("Assess 2 or more sentences in the first tab to build a high-reliability Session Profile.")
        else:
            agg = aggregate_session_results(hist)
            st.subheader(f"Aggregated Profile ({agg['utterance_count']} utterances)")
            st.caption(agg["reliability_note"])
            _render_score_chart(agg["average_scores"])
            for idx, item in enumerate(hist, 1):
                s = item["scores"]
                ref_lbl = item.get("reference_text") or "(Free Speech)"
                st.write(
                    f"**#{idx}** `{ref_lbl}` — Acc `{s['accuracy']:.2f}` | Flu `{s['fluency']:.2f}` | "
                    f"Comp `{s['completeness']:.2f}` | Pro `{s['prosodic']:.2f}`"
                )


if __name__ == "__main__":
    main()
