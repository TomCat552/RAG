from __future__ import annotations

import argparse

from app.bootstrap import bootstrap_application


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Application management commands")
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("init-db", help="Create required database structures")
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    if args.command == "init-db":
        bootstrap_application()


if __name__ == "__main__":
    main()
