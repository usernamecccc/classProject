from __future__ import annotations

import argparse
import sys
from pathlib import Path

from parser.requirement_splitter import collect_requirement_chunks
from pipeline import run_batch_requirements

ROOT_DIR = Path(__file__).resolve().parents[1]
API_DIR = ROOT_DIR / "api"
if str(API_DIR) not in sys.path:
    sys.path.insert(0, str(API_DIR))

from input_service import build_input_package, list_package_items_as_chunks


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Qwen-driven dynamic test generation for multiple requirements")
    parser.add_argument(
        "--req",
        help="Requirement file path (alias of --req-file)",
    )
    parser.add_argument(
        "--req-file",
        help="Single requirement file path, e.g. data/sample_requirements/r_reco_search.md",
    )
    parser.add_argument(
        "--req-dir",
        help="Directory containing multiple requirement files (*.md/*.txt)",
    )
    parser.add_argument(
        "--req-text",
        help="Direct requirement text input (manual mode)",
    )
    parser.add_argument(
        "--req-csv",
        help="CSV file path for requirement import",
    )
    parser.add_argument(
        "--base-url",
        default="http://localhost:3001",
        help="Backend base URL under test",
    )
    parser.add_argument(
        "--output-dir",
        default="data/outputs",
        help="Output directory (JSON/CSV/summary)",
    )
    parser.add_argument(
        "--llm-base-url",
        default="https://dashscope.aliyuncs.com/compatible-mode/v1",
        help="Qwen OpenAI-compatible base URL",
    )
    parser.add_argument(
        "--llm-model",
        default="qwen-plus",
        help="Qwen model name",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    req_file = args.req_file or args.req
    req_dir = args.req_dir
    req_text = args.req_text
    req_csv = args.req_csv
    chosen = [bool(req_file), bool(req_dir), bool(req_text), bool(req_csv)]
    if sum(chosen) != 1:
        raise ValueError("Use exactly one input mode: --req-file/--req, --req-dir, --req-text, or --req-csv.")
    if req_file and not Path(req_file).exists():
        raise FileNotFoundError(f"Requirement file not found: {req_file}")
    if req_dir and not Path(req_dir).exists():
        raise FileNotFoundError(f"Requirement directory not found: {req_dir}")
    if req_csv and not Path(req_csv).exists():
        raise FileNotFoundError(f"CSV file not found: {req_csv}")

    if req_text:
        input_package = build_input_package(
            source_type="manual",
            content=req_text,
            source_name="manual_input.txt",
            uploaded_by="cli",
        )
        chunks = list_package_items_as_chunks(input_package)
    elif req_csv:
        csv_text = Path(req_csv).read_text(encoding="utf-8")
        input_package = build_input_package(
            source_type="csv",
            content=csv_text,
            source_name=Path(req_csv).name,
            uploaded_by="cli",
        )
        chunks = list_package_items_as_chunks(input_package)
    else:
        chunks = collect_requirement_chunks(req_file=req_file, req_dir=req_dir)
    if not chunks:
        raise ValueError("No requirement chunks found from inputs.")

    report = run_batch_requirements(
        requirement_chunks=chunks,
        base_url=args.base_url,
        output_dir=args.output_dir,
        llm_base_url=args.llm_base_url,
        llm_model=args.llm_model,
    )

    print("=== Batch execution completed ===")
    print(f"Requirements total: {report['total_requirements']}")
    print(f"Succeeded: {report['succeeded']} Failed: {report['failed']}")
    print("Output files:")
    for key, value in report["exports"].items():
        print(f"- {key}: {value}")


if __name__ == "__main__":
    main()

