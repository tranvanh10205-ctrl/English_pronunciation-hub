"""Environment & CUDA readiness tests (must pass with CUDA PyTorch on RTX 4050)."""

from __future__ import annotations

import torch

from pronunciation.utils.device import get_device_info, resolve_device


def test_core_audio_and_ml_imports() -> None:
    import einops  # noqa: F401
    import librosa  # noqa: F401
    import soundfile  # noqa: F401
    import torchaudio  # noqa: F401


def test_cuda_is_available_and_no_silent_cpu_fallback() -> None:
    assert torch.cuda.is_available(), (
        f"Expected CUDA PyTorch on RTX 4050, got torch={torch.__version__}, cuda={torch.version.cuda}"
    )
    dev = resolve_device("cuda", require_cuda=True)
    assert dev.type == "cuda"
    info = get_device_info()
    assert len(info["devices"]) >= 1
    # Quick tensor allocation smoke check on GPU
    x = torch.randn(4, 80, 100, device=dev)
    assert x.device.type == "cuda"
