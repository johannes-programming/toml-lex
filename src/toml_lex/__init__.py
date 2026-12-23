"""Quote, join and split TOML keys."""

from __future__ import annotations

__all__: list[str] = ["join", "quote", "split"]

import json
import operator
from typing import TYPE_CHECKING, SupportsIndex, overload

from toml_lex._core.split_index import split_index
from toml_lex._core.split_str import split_str

if TYPE_CHECKING:
    from collections import abc


def join(keys: abc.Iterable[object], *, supports_index: bool = False) -> str:
    """Join keys."""
    return ".".join(quote(x, supports_index=supports_index) for x in keys)


@overload
def quote(string: object, /) -> str:
    """Return a double-quoted TOML string for a key or value."""


@overload
def quote(string: object, /, *, supports_index: bool = False) -> str:
    """Return a double-quoted TOML string for a key or value."""


def quote(string: object, /, *, supports_index: bool = False) -> str:
    """Return a double-quoted TOML string for a key or value."""
    key: str
    if supports_index and isinstance(string, SupportsIndex):
        return str(operator.index(string))
    key = str(string)
    key.encode("utf-8")  # Reject surrogate code points
    return json.dumps(key, ensure_ascii=False).replace("\x7f", r"\u007f")


@overload
def split(string: object) -> list[str]:
    """Split keys."""


@overload
def split(string: object, *, supports_index: bool = False) -> list[int | str]:
    """Split keys."""


def split(
    string: object, *, supports_index: bool = False
) -> list[str] | list[int | str]:
    """Split keys."""
    if supports_index:
        return split_index(string)
    else:
        return split_str(string)
