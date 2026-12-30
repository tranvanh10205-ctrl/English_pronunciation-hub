"""Unit tests for Phase 1 configuration loading, seeding, logging, and directory layout."""

from __future__ import annotations

from pathlib import Path

import pytest

from pronunciation.utils.config import load_project_configs, load_yaml
from pronunciation.utils.device import resolve_device
from pronunciation.utils.logging import setup_logger
from pronunciation.utils.seeding import set_seed


PROJECT_ROOT = Path(__file__).resolve().parent.parent


def test_project_configs_load_cleanly() -> None:
    cfg = load_project_configs(PROJECT_ROOT / "configs")
    for section in ("dataset", "preprocessing", "model", "training", "evaluation"):
        assert section in cfg, f"Missing config section: {section}"
    assert cfg["dataset"]["primary_targets"] == ["accuracy", "fluency", "completeness", "prosodic"]
    assert cfg["model"]["regression_head"]["num_targets"] == 4


def test_load_yaml_missing_raises(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        load_yaml(tmp_path / "does_not_exist.yaml")


def test_resolve_device_cpu_and_invalid() -> None:
    assert resolve_device("cpu", require_cuda=False).type == "cpu"
    with pytest.raises(ValueError):
        resolve_device("tpu", require_cuda=False)


def test_set_seed_deterministic_torch() -> None:
    import torch

    set_seed(123, deterministic=True)
    a = torch.randn(4)
    set_seed(123, deterministic=True)
    b = torch.randn(4)
    assert torch.allclose(a, b)


def test_setup_logger_writes_file(tmp_path: Path) -> None:
    log_path = tmp_path / "test.log"
    logger = setup_logger("test_phase1_logger", log_file=log_path)
    logger.info("phase1 check")
    for h in logger.handlers:
        h.flush()
    assert "phase1 check" in log_path.read_text(encoding="utf-8")


def test_required_directories_exist() -> None:
    for rel in (
        "configs",
        "data/speechocean762",
        "data/processed",
        "data/splits",
        "data/metadata",
        "data/cache",
        "src/pronunciation",
        "scripts",
        "experiments/logs",
        "experiments/checkpoints",
        "experiments/results/dataset_report",
        "experiments/plots",
        "deployment/api",
        "deployment/frontend",
        "tests",
        "docs",
    ):
        assert (PROJECT_ROOT / rel).is_dir(), f"Missing directory: {rel}"
