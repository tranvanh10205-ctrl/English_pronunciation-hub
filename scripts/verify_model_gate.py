"""Automated Model Quality Gate for Model CD (CI/CD release check).

Verifies that a candidate model run meets minimum correlation thresholds on
SpeechOcean762 Test (and optional Vietnamese Test Set / completeness gap checks)
before allowing checkpoint packaging or deployment.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any


DEFAULT_THRESHOLDS = {
    "speaker_accuracy_pcc": 0.85,
    "speaker_fluency_pcc": 0.88,
    "speaker_prosodic_pcc": 0.88,
    "utterance_accuracy_pcc": 0.65,
    "utterance_fluency_pcc": 0.72,
    "utterance_prosodic_pcc": 0.72,
}


def evaluate_quality_gate(
    comparison_path: Path,
    run_name: str = "stage2_w2v2_tstcc_finetune",
    thresholds: dict[str, float] | None = None,
    vn_report_path: Path | None = None,
    min_completeness_gap: float = 2.0,
) -> tuple[bool, list[dict[str, Any]]]:
    """Check model metrics against gate thresholds and return (passed, check_rows)."""
    limits = dict(DEFAULT_THRESHOLDS)
    if thresholds:
        limits.update(thresholds)

    if not comparison_path.exists():
        raise FileNotFoundError(f"Comparison report not found: {comparison_path}")

    data = json.loads(comparison_path.read_text(encoding="utf-8"))
    if run_name not in data:
        raise KeyError(f"Run '{run_name}' not found in {comparison_path}. Available: {list(data.keys())}")

    entry = data[run_name]
    spk = entry["speaker_level"]["per_target"]
    utt = entry["utterance_level"]["per_target"]

    observed = {
        "speaker_accuracy_pcc": float(spk["accuracy"]["pearson_r"]),
        "speaker_fluency_pcc": float(spk["fluency"]["pearson_r"]),
        "speaker_prosodic_pcc": float(spk["prosodic"]["pearson_r"]),
        "utterance_accuracy_pcc": float(utt["accuracy"]["pearson_r"]),
        "utterance_fluency_pcc": float(utt["fluency"]["pearson_r"]),
        "utterance_prosodic_pcc": float(utt["prosodic"]["pearson_r"]),
    }

    checks: list[dict[str, Any]] = []
    for metric_name, min_val in limits.items():
        val = observed[metric_name]
        checks.append(
            {
                "metric": metric_name,
                "observed": round(val, 4),
                "threshold": min_val,
                "passed": val >= min_val,
            }
        )

    # Optional Phase 4 Vietnamese Test Set & completeness separation report
    if vn_report_path is not None and vn_report_path.exists():
        vn = json.loads(vn_report_path.read_text(encoding="utf-8"))
        if "completeness_gap" in vn:
            gap = float(vn["completeness_gap"])
            checks.append(
                {
                    "metric": "vn_completeness_gap",
                    "observed": round(gap, 4),
                    "threshold": min_completeness_gap,
                    "passed": gap >= min_completeness_gap,
                }
            )
        if "speaker_accuracy_pcc" in vn and "min_vn_speaker_accuracy_pcc" in vn:
            val = float(vn["speaker_accuracy_pcc"])
            thr = float(vn["min_vn_speaker_accuracy_pcc"])
            checks.append(
                {
                    "metric": "vn_speaker_accuracy_pcc",
                    "observed": round(val, 4),
                    "threshold": thr,
                    "passed": val >= thr,
                }
            )

    all_passed = all(c["passed"] for c in checks)
    return all_passed, checks


def main() -> int:
    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description="Verify Model Quality Gate before release/deploy.")
    parser.add_argument(
        "--comparison-json",
        type=Path,
        default=root / "experiments" / "results" / "stage2_comparison.json",
        help="Path to stage2_comparison.json report.",
    )
    parser.add_argument(
        "--run-name",
        type=str,
        default="stage2_w2v2_tstcc_finetune",
        help="Model run key inside comparison JSON.",
    )
    parser.add_argument(
        "--vn-report",
        type=Path,
        default=None,
        help="Optional Phase 4 Vietnamese evaluation JSON report.",
    )
    args = parser.parse_args()

    passed, checks = evaluate_quality_gate(
        comparison_path=args.comparison_json,
        run_name=args.run_name,
        vn_report_path=args.vn_report,
    )

    print(f"=== Model Quality Gate: {args.run_name} ===")
    for row in checks:
        status = "PASS" if row["passed"] else "FAIL"
        print(f"  [{status}] {row['metric']:<26} observed={row['observed']:.4f}  (min={row['threshold']:.4f})")

    if passed:
        print("RESULT: MODEL QUALITY GATE PASSED")
        return 0
    print("RESULT: MODEL QUALITY GATE FAILED")
    return 1


if __name__ == "__main__":
    sys.exit(main())
