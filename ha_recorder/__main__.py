from __future__ import annotations

import argparse
from pathlib import Path

from .dump import run_dump
from .sync import run_fetch
from .util import configure_logging


def default_config_path() -> Path:
    return Path(__file__).resolve().parent.parent / "config.toml"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="ha_recorder")
    parser.add_argument("--verbose", action="store_true", help="Enable debug logging")
    subparsers = parser.add_subparsers(dest="command", required=True)

    fetch = subparsers.add_parser("fetch", help="Fetch incremental history from Home Assistant")
    fetch.add_argument(
        "--config",
        type=Path,
        default=default_config_path(),
        help="Path to config TOML file",
    )

    dump = subparsers.add_parser("dump", help="Dump one local day file in text form")
    dump.add_argument("entity_id", help="Entity id to inspect")
    dump.add_argument("--date", help="Local day in YYYY-MM-DD format")
    dump.add_argument("--from", dest="from_time", help="Local start time in HH:MM[:SS] format")
    dump.add_argument("--to", dest="to_time", help="Local end time in HH:MM[:SS] format")
    dump.add_argument(
        "--config",
        type=Path,
        default=default_config_path(),
        help="Path to config TOML file",
    )
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    configure_logging(args.verbose)

    if args.command == "fetch":
        results = run_fetch(args.config)
        total_events = sum(item.fetched for item in results)
        total_days = sum(item.written_days for item in results)
        print(f"Fetched {total_events} events across {len(results)} sensors; wrote {total_days} day files")
        return 0

    if args.command == "dump":
        print(run_dump(args.config, args.entity_id, args.date, args.from_time, args.to_time))
        return 0

    parser.error(f"Unsupported command: {args.command}")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
