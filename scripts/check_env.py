"""Verify Python, PyTorch, CUDA GPU, torchaudio, and project dependencies."""

from __future__ import annotations

import argparse
import json
import sys

from pronunciation.utils.device import get_device_info, resolve_device


REQUIRED_MODULES = [
    "torch",
    "torchaudio",
    "numpy",
    "scipy",
    "pandas",
    "librosa",
    "soundfile",
    "sklearn",
    "einops",
    "yaml",
    "matplotlib",
    "psutil",
    "pytest",
]


def check_modules() -> dict[str, str]:
    """Attempt importing core project dependencies and record versions or errors."""
    results: dict[str, str] = {}
    for mod in REQUIRED_MODULES:
        try:
            loaded = __import__(mod)
            results[mod] = str(getattr(loaded, "__version__", "installed"))
        except Exception as exc:
            results[mod] = f"ERROR: {type(exc).__name__}: {exc}"
    return results


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify CUDA and Python environment.")
    parser.add_argument("--allow-cpu", action="store_true", help="Do not fail exit code if CUDA is unavailable.")
    args = parser.parse_args()

    modules = check_modules()
    device_info = get_device_info()
    report = {
        "python_executable": sys.executable,
        "python_version": sys.version.split()[0],
        "device_info": device_info,
        "modules": modules,
    }
    print(json.dumps(report, indent=2))

    has_import_error = any(v.startswith("ERROR:") for v in modules.values())
    if has_import_error:
        return 1
    if not args.allow_cpu:
        resolve_device("cuda", require_cuda=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
