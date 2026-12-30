"""GPU/CUDA device verification utilities without silent CPU fallback."""

from __future__ import annotations

import os
from typing import Any

import torch


def resolve_device(requested: str = "cuda", require_cuda: bool = True) -> torch.device:
    """Resolve PyTorch device; raise RuntimeError if CUDA is required but unavailable."""
    req = requested.lower().strip()
    if req.startswith("cuda"):
        if not torch.cuda.is_available():
            if require_cuda:
                raise RuntimeError(
                    "CUDA requested (require_cuda=True) but torch.cuda.is_available() is False. "
                    f"Installed torch={torch.__version__}, torch.version.cuda={torch.version.cuda}. "
                    "Do not silently fall back to CPU; install CUDA-enabled PyTorch."
                )
            return torch.device("cpu")
        return torch.device(req)
    if req == "cpu":
        return torch.device("cpu")
    raise ValueError(f"Unsupported device string: {requested!r}")


def get_device_info() -> dict[str, Any]:
    """Return structured PyTorch, CUDA, and GPU device diagnostics (ZeroGPU-safe)."""
    force_cpu = os.environ.get("DEVICE", "").strip().lower() == "cpu"
    cuda_ok = False if force_cpu else bool(torch.cuda.is_available())
    devices: list[dict[str, Any]] = []
    if cuda_ok:
        for idx in range(torch.cuda.device_count()):
            try:
                props = torch.cuda.get_device_properties(idx)
                free_bytes, total_bytes = torch.cuda.mem_get_info(idx)
                devices.append(
                    {
                        "index": idx,
                        "name": props.name,
                        "total_vram_gb": round(total_bytes / (1024**3), 2),
                        "free_vram_gb": round(free_bytes / (1024**3), 2),
                        "compute_capability": f"{props.major}.{props.minor}",
                    }
                )
            except Exception as exc:
                devices.append({"index": idx, "warning": str(exc)})
    return {
        "torch_version": torch.__version__,
        "torch_cuda_version": torch.version.cuda,
        "cuda_available": cuda_ok,
        "cudnn_available": False if force_cpu else bool(torch.backends.cudnn.is_available()),
        "devices": devices,
    }
