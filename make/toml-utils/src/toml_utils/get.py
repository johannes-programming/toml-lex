"""Retrieve values from TOML files."""

from __future__ import annotations

__all__: list[str] = ["main", "parse_args", "run"]

import argparse
import logging
import tomllib
from typing import TYPE_CHECKING, Any

from open_arg import open_arg

if TYPE_CHECKING:
    import io
    from collections import abc


def get_from_file(
    *,
    infile: str,
    keys: abc.Iterable[str],
) -> Any:
    """Retrieve a nested value from a TOML file by its keys."""
    data: dict[str, Any] | list[Any]
    stream: io.BufferedReader
    x: str
    with open_arg(infile, "rb") as stream:
        data = tomllib.load(stream)
    for x in keys:
        try:
            if isinstance(data, dict):
                data = data[str(x)]
            else:
                data = data[int(x)]
        except Exception:
            return None
    return data


def main(args: abc.Iterable[str] | None = None) -> int:
    """Run the TOML retrieval command-line interface."""
    space: argparse.Namespace
    try:
        space = parse_args(args)
        run(**vars(space))
    except SystemExit as exit:
        if isinstance(exit.code, int):
            return int(exit.code)
        else:
            return int(bool(exit.code))
    except BaseException as exc:
        logging.exception(exc)
        return 1
    else:
        return 0


def parse_args(args: abc.Iterable[str] | None = None) -> argparse.Namespace:
    """Parse TOML retrieval command-line arguments."""
    parser: argparse.ArgumentParser
    parser = argparse.ArgumentParser(
        add_help=False,
        description="Get from TOML.",
        fromfile_prefix_chars="@",
        prog="toml_get",
    )
    parser.add_argument(
        "--default",
    )
    parser.add_argument(
        "--infile",
        action="append",
        default=[],
        dest="infiles",
    )
    parser.add_argument(
        "--key",
        action="append",
        default=[],
        dest="keys",
    )
    parser.add_argument(
        "--outfile",
        default="-",
    )
    parser.add_argument(
        "--outstring",
        default="%s\n",
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
    )
    parser.add_argument(
        "-h",
        "--help",
        action="help",
        help="Print this message and return.",
    )
    return parser.parse_args(args)


def run(
    *,
    default: object = None,
    infiles: abc.Iterable[str] = (),
    keys: abc.Iterable[str] = (),
    outfile: str = "-",
    outstring: str = "%s\n",
    overwrite: bool = False,
) -> None:
    """Write the first matching formatted TOML value or the default."""
    ans: object
    infile: str
    keys_: list[str]
    stream: Any
    ans = None
    keys_ = list(keys)
    for infile in infiles:
        ans = get_from_file(
            infile=infile,
            keys=keys_,
        )
        if ans is not None:
            break
    if ans is not None:
        try:
            ans = outstring % ans
        except Exception:
            ans = None
    if ans is None:
        ans = default
    if ans is None:
        return
    with open_arg(outfile, "w" if overwrite else "x") as stream:
        print(ans, end="", file=stream)
