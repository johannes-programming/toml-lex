"""Parse command-line arguments for TOML sorting."""

from __future__ import annotations

__all__: list[str] = ["parse_args"]


import argparse
from typing import TYPE_CHECKING

from ..enum.Instruction import Instruction
from ..enum.Selector import Selector

if TYPE_CHECKING:
    from collections import abc


def parse_args(args: abc.Iterable[str] | None = None) -> argparse.Namespace:
    """Parse TOML sorting command-line arguments."""
    parser: argparse.ArgumentParser
    parser = argparse.ArgumentParser(
        description="Sort TOML.",
        fromfile_prefix_chars="@",
        prog="sort",
    )
    parser.add_argument(
        "--all-indices",
        action="append_const",
        const=Selector.ALL_INDICES,
        dest="instructions",
    )
    parser.add_argument(
        "--all-keys",
        action="append_const",
        const=Selector.ALL_KEYS,
        dest="instructions",
    )
    parser.add_argument(
        "--exclude",
        action="append",
        default=[],
    )
    parser.add_argument(
        "--index",
        action="append",
        dest="instructions",
        type=int,
    )
    parser.add_argument(
        "--key",
        action="append",
        dest="instructions",
    )
    parser.add_argument(
        "--sort",
        action="append_const",
        const=Instruction.SORT,
        dest="instructions",
    )
    parser.add_argument(
        "--sort-reverse",
        action="append_const",
        const=Instruction.SORT_REVERSE,
        dest="instructions",
    )
    parser.add_argument(
        "include",
        nargs="*",
        default=[],
    )
    parser.set_defaults(instructions=[])
    return parser.parse_args(args)
