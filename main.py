from __future__ import annotations

import argparse
import sys
from datetime import date, datetime
from pathlib import Path

from data_loader import DataLoadError
from logger import get_logger
from processor import DataValidationError
from workflows import (
    daily_summary,
    follow_up_leads,
    lead_conversion_rate,
    weekly_pipeline_report,
)


SUPPORTED_COMMANDS: tuple[str, ...] = (
    "daily_summary",
    "follow_up_leads",
    "weekly_pipeline_report",
    "lead_conversion_rate",
)


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="agentic-sales",
        description="Deterministic internal sales workflow automation (CLI).",
    )
    parser.add_argument(
        "command",
        nargs="?",
        help=f"One of: {', '.join(SUPPORTED_COMMANDS)}",
    )
    parser.add_argument(
        "--data",
        default="leads.csv",
        help="Path to leads CSV (default: leads.csv)",
    )
    parser.add_argument(
        "--as-of",
        dest="as_of",
        default=None,
        help="Reference date (YYYY-MM-DD). Omit to use today's date.",
    )
    parser.add_argument(
        "--save-csv",
        action="store_true",
        help="Save workflow rows as CSV (when applicable).",
    )
    parser.add_argument(
        "--save-json",
        action="store_true",
        help="Save workflow JSON output under ./outputs/.",
    )
    parser.add_argument(
        "--min-days",
        type=int,
        default=7,
        help="Min days since last contact (follow_up_leads only).",
    )
    return parser.parse_args(argv)


def parse_as_of(as_of: str | None) -> date:
    if not as_of:
        return date.today()
    return datetime.strptime(as_of, "%Y-%m-%d").date()


def prompt_for_command() -> str:
    print("Enter command:")
    for c in SUPPORTED_COMMANDS:
        print(f"  - {c}")
    cmd = input("> ").strip()
    return cmd


def run_command(args: argparse.Namespace) -> int:
    logger = get_logger()
    command = args.command or prompt_for_command()
    if command not in SUPPORTED_COMMANDS:
        print(f"Unknown command: {command!r}", file=sys.stderr)
        return 2

    try:
        as_of = parse_as_of(args.as_of)
    except ValueError:
        print("Invalid --as-of. Expected YYYY-MM-DD.", file=sys.stderr)
        return 2

    data_path = Path(args.data)

    logger.info(
        "cli_command",
        command=command,
        data_path=str(data_path),
        as_of=as_of.isoformat(),
        save_csv=args.save_csv,
        save_json=args.save_json,
    )

    try:
        if command == "daily_summary":
            result = daily_summary(
                data_path,
                as_of=as_of,
                save_json=args.save_json,
            )
        elif command == "follow_up_leads":
            result = follow_up_leads(
                data_path,
                as_of=as_of,
                min_days_since_contact=args.min_days,
                save_csv=args.save_csv,
                save_json=args.save_json,
            )
        elif command == "weekly_pipeline_report":
            result = weekly_pipeline_report(
                data_path,
                as_of=as_of,
                save_json=args.save_json,
            )
        elif command == "lead_conversion_rate":
            result = lead_conversion_rate(
                data_path,
                as_of=as_of,
                save_json=args.save_json,
            )
        else:
            print(f"Unsupported command: {command!r}", file=sys.stderr)
            return 2

        print(result.to_json_text())
        return 0
    except (DataLoadError, DataValidationError) as e:
        logger.error("workflow_failed", command=command, error=str(e))
        print(str(e), file=sys.stderr)
        return 1
    except Exception as e:
        logger.exception("unexpected_error", command=command, error=str(e))
        print("Unexpected error occurred. Check logs/agentic_sales.log", file=sys.stderr)
        return 1


def main() -> None:
    raise SystemExit(run_command(parse_args(sys.argv[1:])))


if __name__ == "__main__":
    main()
