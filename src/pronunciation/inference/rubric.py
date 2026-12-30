"""Rubric interpretation and multi-utterance session aggregation."""

from __future__ import annotations

from typing import Any, Sequence


SCORE_RANGE = [0.0, 10.0]


def _band_label(score: float) -> str:
    if score >= 8.5:
        return "Excellent"
    if score >= 7.0:
        return "Good"
    if score >= 5.0:
        return "Fair / Needs Practice"
    return "Needs Significant Improvement"


def interpret_scores(
    scores: dict[str, float],
    has_reference_text: bool,
    missing_words: Sequence[str] = (),
    unclear_words: Sequence[str] = (),
) -> dict[str, Any]:
    """Build structured explanations for the four criteria plus derived overall summary."""
    acc = scores["accuracy"]
    flu = scores["fluency"]
    comp = scores["completeness"]
    pro = scores["prosodic"]

    acc_tip = (
        "Phoneme articulation is clear and accurate."
        if acc >= 8.0
        else (
            f"Focus on clearer consonant/vowel articulation (especially: {', '.join(list(unclear_words)[:4])})."
            if unclear_words
            else "Practice distinct vowel/consonant pronunciation on stressed syllables."
        )
    )
    flu_tip = (
        "Smooth delivery with natural pacing and minimal hesitation."
        if flu >= 8.0
        else "Reduce mid-sentence pauses and practice reading phrase groups continuously."
    )
    if not has_reference_text:
        comp_tip = "Reference sentence was not provided; provide a target sentence to verify word completeness."
    elif missing_words:
        comp_tip = f"Omitted or very weak words detected: {', '.join(missing_words)}."
    else:
        comp_tip = "All target words in the reference sentence were spoken."

    pro_tip = (
        "Natural intonation, rhythm, and sentence stress."
        if pro >= 8.0
        else "Work on sentence rhythm, word stress contrast, and natural pitch contour."
    )

    cards = {
        "accuracy": {
            "score": round(acc, 2),
            "range": SCORE_RANGE,
            "level": _band_label(acc),
            "reliable": True,
            "explanation": acc_tip,
        },
        "fluency": {
            "score": round(flu, 2),
            "range": SCORE_RANGE,
            "level": _band_label(flu),
            "reliable": True,
            "explanation": flu_tip,
        },
        "completeness": {
            "score": round(comp, 2),
            "range": SCORE_RANGE,
            "level": _band_label(comp) if has_reference_text else "Unverified (No Reference Text)",
            "reliable": bool(has_reference_text),
            "explanation": comp_tip,
        },
        "prosodic": {
            "score": round(pro, 2),
            "range": SCORE_RANGE,
            "level": _band_label(pro),
            "reliable": True,
            "explanation": pro_tip,
        },
    }

    # Derived summary (explicitly NOT claimed as an independently trained 'total' target)
    if has_reference_text:
        derived = 0.35 * acc + 0.25 * flu + 0.15 * comp + 0.25 * pro
        basis = "Weighted summary of 4 criteria (0.35*accuracy + 0.25*fluency + 0.15*completeness + 0.25*prosodic); derived heuristic, not ground-truth total."
    else:
        derived = (acc + flu + pro) / 3.0
        basis = "Mean of 3 acoustic criteria (accuracy, fluency, prosodic); completeness excluded without reference text."

    return {
        "criteria": cards,
        "overall_summary": {
            "derived_score": round(float(derived), 2),
            "range": SCORE_RANGE,
            "level": _band_label(derived),
            "note": basis,
        },
    }


def aggregate_session_results(results: Sequence[dict[str, Any]]) -> dict[str, Any]:
    """Aggregate multiple utterance assessments into a higher-reliability speaker profile."""
    if not results:
        raise ValueError("Cannot aggregate empty session results")
    n = len(results)
    avg_scores = {
        k: round(sum(float(r["scores"][k]) for r in results) / n, 2)
        for k in ("accuracy", "fluency", "completeness", "prosodic")
    }
    any_ref = all(bool(r.get("has_reference_text")) for r in results)
    summary = interpret_scores(avg_scores, has_reference_text=any_ref)
    return {
        "utterance_count": n,
        "average_scores": avg_scores,
        "session_assessment": summary,
        "reliability_note": (
            "Multi-sentence aggregation reduces single-utterance variance "
            "(test speaker-level Pearson r reaches 0.866–0.902)."
        ),
    }
