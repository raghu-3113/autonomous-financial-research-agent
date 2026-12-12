"""Command-line entry point for the same graph used by Streamlit."""

import argparse
from pathlib import Path

from workflow.graph_builder import build_graph


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "query", nargs="?", default="What supply chain risks does Apple face?"
    )
    parser.add_argument(
        "--live", action="store_true", help="Request Yahoo Finance market data"
    )
    parser.add_argument(
        "--model", action="store_true", help="Send question and sources to OpenRouter"
    )
    parser.add_argument("--output", type=Path, help="Save a new Markdown file")
    args = parser.parse_args()
    try:
        result = build_graph().invoke(
            {"query": args.query, "live": args.live, "use_model": args.model}
        )
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            with args.output.open("x", encoding="utf-8") as report:
                report.write(result["report"])
    except (ValueError, OSError) as error:
        parser.error(str(error))
    print(result["report"])


if __name__ == "__main__":
    main()
