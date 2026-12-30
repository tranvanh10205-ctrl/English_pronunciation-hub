"""YAML configuration loading utilities."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml


DEFAULT_CONFIG_FILES = (
    "dataset.yaml",
    "preprocessing.yaml",
    "model.yaml",
    "training.yaml",
    "evaluation.yaml",
)


def load_yaml(path: str | Path) -> dict[str, Any]:
    """Load a YAML file and return a top-level dictionary."""
    cfg_path = Path(path)
    if not cfg_path.exists():
        raise FileNotFoundError(f"Config file not found: {cfg_path}")
    with cfg_path.open("r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle) or {}
    if not isinstance(data, dict):
        raise ValueError(f"Expected mapping at root of {cfg_path}, got {type(data).__name__}")
    return data


def deep_merge_dicts(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    """Recursively merge ``override`` into a copy of ``base``."""
    out = dict(base)
    for k, v in override.items():
        if k in out and isinstance(out[k], dict) and isinstance(v, dict):
            out[k] = deep_merge_dicts(out[k], v)
        else:
            out[k] = v
    return out


def load_project_configs(config_dir: str | Path = "configs", override_path: str | Path | None = None) -> dict[str, Any]:
    """Load and merge standard YAML config files from ``config_dir`` with optional override."""
    base = Path(config_dir)
    merged: dict[str, Any] = {}
    for fname in DEFAULT_CONFIG_FILES:
        fpath = base / fname
        if fpath.exists():
            merged.update(load_yaml(fpath))
    if override_path is not None:
        merged = deep_merge_dicts(merged, load_yaml(override_path))
    return merged
