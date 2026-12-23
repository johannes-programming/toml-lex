"""Quote, join and split TOML keys."""

from __future__ import annotations

__all__: list[str] = ["join", "quote", "split"]

import json
import operator
from typing import TYPE_CHECKING, SupportsIndex

from toml_lex._core.split import split

if TYPE_CHECKING:
    from collections import abc


def join(
    items: abc.Iterable[object], /, *, supports_index: bool = False
) -> str:
    """Join keys."""
    return ".".join(quote(x, supports_index=supports_index) for x in items)


def quote(item: object, /, *, supports_index: bool = False) -> str:
    """Return a double-quoted TOML value for a key or value."""
    key: str
    if supports_index and isinstance(item, SupportsIndex):
        return str(operator.index(item))
    key = str(item)
    key.encode("utf-8")  # Reject surrogate code points
    return json.dumps(key, ensure_ascii=False).replace("\x7f", r"\u007f")
