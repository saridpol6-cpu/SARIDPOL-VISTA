"""Command line entry point.

Usage:
    python -m saridpol_vista --version
    python -m saridpol_vista --check-config configs/default.yaml
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence

from . import __phase__, __version__
from .config import config_hash, load_config
from .errors import ConfigError

DEFAULT_CONFIG = "configs/default.yaml"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="vista",
        description="SARIDPOL VISTA - configuration and status tool.",
    )
    parser.add_argument("--version", action="store_true", help="print the version and exit")
    parser.add_argument(
        "--check-config",
        metavar="PATH",
        default=None,
        help=f"validate a YAML configuration file (default: {DEFAULT_CONFIG})",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    if args.version:
        print(f"SARIDPOL VISTA {__version__} ({__phase__})")
        return 0

    path = args.check_config or DEFAULT_CONFIG
    try:
        cfg = load_config(path)
    except ConfigError as exc:
        print(f"config error: {exc}", file=sys.stderr)
        return 2

    print(f"config OK: {path}")
    print(f"mode: {cfg.mode}")
    print(f"symbol: {cfg.symbol.name}")
    print(f"config hash: {config_hash(cfg)}")
    print("status: engines 01-05 available as libraries; live trading is blocked")
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
