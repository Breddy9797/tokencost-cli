"""Command-line interface for tokencost-cli."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import List, Optional

from . import __version__
from .estimator import MODEL_PROFILES, estimate_directory


def build_parser() -> argparse.ArgumentParser:
    """Build CLI argument parser."""
    parser = argparse.ArgumentParser(
        prog="tokencost",
        description="Offline token estimator and cost budget analyzer for LLM projects.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    subparsers = parser.add_subparsers(dest="command", required=True)

    analyze_cmd = subparsers.add_parser("analyze", help="Analyze a file or directory.")
    analyze_cmd.add_argument("target", nargs="?", default=".", help="Path to analyze (default: .)")
    analyze_cmd.add_argument(
        "--model",
        choices=sorted(MODEL_PROFILES.keys()),
        default="gpt-6.3-astra",
        help="Target model profile (default: gpt-6.3-astra)",
    )
    analyze_cmd.add_argument(
        "--format",
        choices=("text", "json", "markdown"),
        default="text",
        help="Output format (default: text)",
    )
    analyze_cmd.add_argument(
        "--max-context-ratio",
        type=float,
        default=None,
        help="Fail with exit code 1 if total tokens exceed this fraction of context window (e.g. 0.5).",
    )

    subparsers.add_parser("models", help="List built-in model pricing profiles.")
    return parser


def _render_markdown(report: dict[str, object]) -> str:
    """Render report as a GitHub PR-friendly Markdown summary."""
    lines = [
        f"### TokenCost Report (`{report['model']}`)",
        "",
        f"- **Files scanned:** {report['file_count']}",
        f"- **Estimated tokens:** {report['total_tokens']:,}",
        f"- **Context utilization:** {float(report['context_utilization']) * 100:.2f}% of {report['context_window']:,}",
        f"- **Estimated input cost:** ${float(report['estimated_input_cost_usd']):.6f}",
        "",
        "| File | Tokens | Input Cost (USD) |",
        "| --- | ---: | ---: |",
    ]
    for item in list(report["files"])[:15]:  # type: ignore[arg-type]
        lines.append(
            f"| `{item['file_path']}` | {item['estimated_tokens']:,} | ${item['input_cost_usd']:.6f} |"
        )
    return "\n".join(lines)


def main(argv: Optional[List[str]] = None) -> int:
    """CLI entrypoint."""
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "models":
        for name, profile in sorted(MODEL_PROFILES.items()):
            print(
                f"{name:16s} ctx={profile.context_window:>7,d}  "
                f"in=${profile.input_cost_per_1m:.2f}/1M  out=${profile.output_cost_per_1m:.2f}/1M"
            )
        return 0

    if args.command == "analyze":
        target = Path(args.target)
        if not target.exists():
            print(f"Error: path '{target}' does not exist.", file=sys.stderr)
            return 2

        report = estimate_directory(
            target,
            model=args.model,
            max_context_ratio=args.max_context_ratio,
        )

        if args.format == "json":
            print(json.dumps(report, indent=2))
        elif args.format == "markdown":
            print(_render_markdown(report))
        else:
            print(
                f"Model: {report['model']} (ctx={report['context_window']:,})\n"
                f"Files: {report['file_count']} | Tokens: {report['total_tokens']:,} | "
                f"Est. Input Cost: ${float(report['estimated_input_cost_usd']):.6f}"
            )
            for item in list(report["files"])[:10]:  # type: ignore[arg-type]
                print(f"  {item['estimated_tokens']:>7,d} tok  {item['file_path']}")

        return 1 if report["exceeds_budget"] else 0

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
