from __future__ import annotations

import argparse
import json
from pathlib import Path

from src.ai_assessment.pipeline import run_pipeline


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="AI Engineer assessment pipeline")
    parser.add_argument("--inputs", nargs="+", required=True, help="Input document paths")
    parser.add_argument("--task", required=True, help="Path to task JSON")
    parser.add_argument("--output-dir", default="outputs/run", help="Directory for outputs")
    parser.add_argument(
        "--memory-path",
        default="outputs/edit_memory.json",
        help="Path for learned edit memory",
    )
    parser.add_argument(
        "--edited-draft",
        default=None,
        help="Optional edited draft path used to learn improvements",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    summary = run_pipeline(
        input_paths=args.inputs,
        task_path=args.task,
        output_dir=args.output_dir,
        memory_path=args.memory_path,
        edited_draft_path=args.edited_draft,
    )
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
