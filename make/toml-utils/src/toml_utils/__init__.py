"""Provide utilities for working with TOML files."""

from __future__ import annotations

__all__: list[str] = ["main", "run"]

import logging
import sys
from typing import TYPE_CHECKING, Any, Literal

from superparsing import SuperParser, SuperParserError

from toml_utils import canonicalize, get, sort

if TYPE_CHECKING:
    from collections import abc


def main(args: abc.Iterable[str] | None = None) -> int:
    """Run the TOML utilities command-line interface."""
    parsed: list[str]
    parser: SuperParser
    try:
        parser = SuperParser(
            description="Utilities for working with TOML files.",
            prog="toml_utils",
        )
        parser.sub_name = "util"
        parser.edit_help_flag(
            opts=("-h", "--help"),
        )
        parser.add_sub(
            help="Canonicalize 'pyproject.toml' files.",
            name="canonicalize",
        )
        parser.add_sub(
            help="Get values from TOML.",
            name="get",
        )
        parser.add_sub(
            help="Sort TOML.",
            name="sort",
        )
        try:
            parsed = parser.parse_args(args)
        except SuperParserError as exc:
            print(parser.usage(), file=sys.stderr)
            logging.error(exc)
            return 2
    except BaseException as exc:
        logging.exception(exc)
        return 1
    if not parsed:
        return 0
    if parsed[0] == "canonicalize":
        return canonicalize.main(parsed[1:])
    if parsed[0] == "get":
        return get.main(parsed[1:])
    if parsed[0] == "sort":
        return sort.main(parsed[1:])
    logging.error(f"Unknown util: {parsed[0]!r}")
    return 1


def run(
    util: Literal["canonicalize", "get", "sort"],
    /,
    *args: Any,
    **kwargs: Any,
) -> None:
    """Dispatch to the requested TOML utility."""
    if util == "canonicalize":
        canonicalize.run(*args, **kwargs)
    elif util == "get":
        get.run(*args, **kwargs)
    elif util == "sort":
        sort.run(*args, **kwargs)
    raise TypeError(f"Unknown util: {util!r}")


if __name__ == "__main__":
    sys.exit(main())
