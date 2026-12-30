"""Stage and deploy the clean AI Backend bundle to a 100% Free Hugging Face Space (Gradio SDK).

Usage:
    python scripts/deploy_hf_space.py --space-id <hf-username>/<space-name>
Requires prior login via `hf auth login` or `HF_TOKEN` environment variable.
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import tempfile
from pathlib import Path


INCLUDE_FILES = [
    "pyproject.toml",
    "source.html",
    "experiments/checkpoints/stage2_w2v2_tstcc_rnc_v2/ckp_best.pt",
    "experiments/checkpoints/stage2_w2v2_tstcc_rnc_v2/run_config.json",
    "experiments/checkpoints/stage1_supervised_bigru_cccmse/ckp_best.pt",
    "experiments/checkpoints/stage1_supervised_bigru_cccmse/run_config.json",
]

INCLUDE_DIRS = [
    "src",
    "configs",
    "deployment",
    "data/metadata",
]


def stage_hf_bundle(project_root: Path, staging_dir: Path) -> None:
    """Copy only production AI backend files into a clean Free Gradio SDK HF Space folder."""
    staging_dir.mkdir(parents=True, exist_ok=True)

    # Space root files for Free Gradio SDK (runs `python app.py` on port 7860)
    hf_dir = project_root / "deployment" / "hf_space"
    shutil.copy2(hf_dir / "README.md", staging_dir / "README.md")
    shutil.copy2(hf_dir / "app.py", staging_dir / "app.py")
    shutil.copy2(hf_dir / "requirements.txt", staging_dir / "requirements.txt")
    shutil.copy2(hf_dir / "packages.txt", staging_dir / "packages.txt")

    for rel in INCLUDE_FILES:
        src = project_root / rel
        if not src.exists():
            raise FileNotFoundError(f"Required deploy file missing: {src}")
        dst = staging_dir / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)

    for rel_dir in INCLUDE_DIRS:
        src_dir = project_root / rel_dir
        dst_dir = staging_dir / rel_dir
        shutil.copytree(
            src_dir,
            dst_dir,
            ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store"),
            dirs_exist_ok=True,
        )


def main() -> None:
    parser = argparse.ArgumentParser(description="Upload Free Gradio+FastAPI bundle to Hugging Face Spaces.")
    parser.add_argument("--space-id", required=True, help="Target HF Space repo ID, e.g. username/pronun-ai-api")
    parser.add_argument("--dry-run", action="store_true", help="Stage bundle and print file count without uploading.")
    args = parser.parse_args()

    project_root = Path(__file__).resolve().parents[1]
    with tempfile.TemporaryDirectory(prefix="hf_space_stage_") as tmp:
        stage_dir = Path(tmp)
        stage_hf_bundle(project_root, stage_dir)
        files = [p for p in stage_dir.rglob("*") if p.is_file()]
        total_mb = sum(p.stat().st_size for p in files) / (1024 * 1024)
        print(f"Staged {len(files)} files ({total_mb:.2f} MB) for Free Gradio HF Space '{args.space_id}'.")

        if args.dry_run:
            print("Dry run complete (no upload performed).")
            return

        cmd = ["hf", "upload", args.space_id, str(stage_dir), ".", "--repo-type", "space"]
        print("Running:", " ".join(cmd))
        subprocess.run(cmd, check=True)
        print(f"Upload complete! Monitor build at: https://huggingface.co/spaces/{args.space_id}")


if __name__ == "__main__":
    main()
