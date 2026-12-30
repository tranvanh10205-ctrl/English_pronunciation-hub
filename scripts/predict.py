"""CLI pronunciation assessment tool for single recordings or multi-sentence sessions.

Examples:
    .venv\\Scripts\\python.exe scripts\\predict.py --audio path/to/sample.wav --reference-text "WE CALL IT BEAR"
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from pronunciation.inference import PronunciationPredictor, aggregate_session_results


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Assess English pronunciation from WAV audio.")
    parser.add_argument("--audio", nargs="+", required=True, help="One or more WAV file paths.")
    parser.add_argument(
        "--reference-text",
        nargs="*",
        default=None,
        help="Optional reference sentence(s) matching --audio (Guided Reading mode).",
    )
    parser.add_argument(
        "--reference-source",
        default="user",
        choices=("user", "dataset"),
        help="Provenance label for provided reference text.",
    )
    parser.add_argument(
        "--model-run",
        default="stage2_w2v2_tstcc_finetune",
        help="Checkpoint directory name under experiments/checkpoints/.",
    )
    parser.add_argument("--device", default="cuda", help="Torch device ('cuda' or 'cpu').")
    parser.add_argument("--allow-cpu", action="store_true", help="Allow CPU fallback if CUDA unavailable.")
    parser.add_argument("--output-json", default=None, help="Optional path to save JSON output.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    project_root = Path(__file__).resolve().parent.parent
    predictor = PronunciationPredictor(
        project_root=project_root,
        run_name=args.model_run,
        device=args.device,
        require_cuda=not args.allow_cpu,
    )

    refs = args.reference_text or []
    results = []
    for idx, audio_file in enumerate(args.audio):
        ref = refs[idx] if idx < len(refs) else (refs[0] if len(refs) == 1 and len(args.audio) == 1 else None)
        res = predictor.predict(
            audio_path=audio_file,
            reference_text=ref,
            reference_source=args.reference_source,
        )
        # Store only file basename in output (never leak full host paths)
        res["file_name"] = Path(audio_file).name
        results.append(res)

    payload = results[0] if len(results) == 1 else {
        "utterances": results,
        "session": aggregate_session_results(results),
    }

    rendered = json.dumps(payload, indent=2)
    if args.output_json:
        out_path = Path(args.output_json)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(rendered + "\n", encoding="utf-8")
    print(rendered)


if __name__ == "__main__":
    main()
