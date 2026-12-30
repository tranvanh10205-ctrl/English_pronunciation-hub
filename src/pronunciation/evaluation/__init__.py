"""Independent per-target regression evaluation metrics and test evaluator."""

from .evaluator import (
    compute_completeness_diagnostics,
    compute_speaker_level_metrics,
    compute_total_metadata_correlations,
    evaluate_checkpoint,
    generate_evaluation_plots,
    predict_dataset,
)
from .metrics import PRIMARY_TARGETS, compute_regression_metrics

__all__ = [
    "PRIMARY_TARGETS",
    "compute_regression_metrics",
    "predict_dataset",
    "compute_completeness_diagnostics",
    "compute_speaker_level_metrics",
    "compute_total_metadata_correlations",
    "generate_evaluation_plots",
    "evaluate_checkpoint",
]
