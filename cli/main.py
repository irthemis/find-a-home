"""Entry point for the ``find-a-home`` CLI.

Dispatches to subcommands:
    find-a-home analyze  — purchase financial breakdown
    find-a-home search   — scrape listings and export CSV
"""

import argparse

from cli import analyze, search


def build_parser() -> argparse.ArgumentParser:
    """Build the top-level argument parser with subcommands.

    Returns:
        Configured argument parser with ``analyze`` and ``search`` subcommands.
    """
    parser = argparse.ArgumentParser(
        prog="find-a-home",
        description="Home search and purchase analysis tools",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    analyze.register(subparsers)
    search.register(subparsers)
    return parser


def main() -> None:
    """Parse arguments and dispatch to the selected subcommand handler."""
    parser = build_parser()
    args = parser.parse_args()
    args.handler(args)


if __name__ == "__main__":
    main()
