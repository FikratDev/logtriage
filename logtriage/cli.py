import argparse
import sys

from logtriage.analyzer import analyze
from logtriage.parser import parse_lines, Level
from logtriage.report import to_text, to_json


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="logtriage",
        description="Parse a log file and surface what actually needs attention.",
    )
    parser.add_argument("file", help="path to the log file (or '-' for stdin)")
    parser.add_argument("--top", type=int, default=10, help="number of top patterns to show (default: 10)")
    parser.add_argument(
        "--min-level",
        choices=["DEBUG", "INFO", "WARN", "ERROR"],
        default="WARN",
        help="minimum level to include in pattern analysis (default: WARN)",
    )
    parser.add_argument("--json", action="store_true", help="output as JSON instead of a text report")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    if args.file == "-":
        lines = sys.stdin.readlines()
    else:
        try:
            with open(args.file, encoding="utf-8", errors="replace") as f:
                lines = f.readlines()
        except FileNotFoundError:
            print(f"logtriage: no such file: {args.file}", file=sys.stderr)
            return 1

    entries = parse_lines(lines)
    report = analyze(entries, top_n=args.top, min_level=Level(args.min_level))

    print(to_json(report) if args.json else to_text(report))
    return 0


if __name__ == "__main__":
    sys.exit(main())
