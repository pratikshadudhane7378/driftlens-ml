"""Command-line interface for DriftLens."""

import argparse
import json
import sys
from pathlib import Path

from .core import analyze_files


def main(argv=None):
    parser = argparse.ArgumentParser(description="Compare baseline and current CSV data for feature drift.")
    parser.add_argument("baseline", help="path to the reference/baseline CSV")
    parser.add_argument("current", help="path to the current CSV")
    parser.add_argument("--bins", type=int, default=10, help="quantile bins for numeric columns (default: 10)")
    parser.add_argument("--output", help="write JSON report to this path instead of stdout")
    args = parser.parse_args(argv)

    try:
        report = analyze_files(args.baseline, args.current, bins=args.bins)
    except (OSError, UnicodeError, csv_error_types(), ValueError) as error:
        parser.error(str(error))

    rendered = json.dumps(report, indent=2, ensure_ascii=False) + "\n"
    if args.output:
        Path(args.output).write_text(rendered, encoding="utf-8")
    else:
        sys.stdout.write(rendered)
    return 0


def csv_error_types():
    import csv

    return csv.Error
