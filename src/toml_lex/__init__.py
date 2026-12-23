"""Quote, join and split TOML keys."""

from __future__ import annotations

__all__: list[str] = ["join", "quote", "split"]

import json
from typing import TYPE_CHECKING

from toml_lex._core.split import split

if TYPE_CHECKING:
    from collections import abc


def join(keys: abc.Iterable[object]) -> str:
    """Join keys."""
    return ".".join(map(quote, keys))


def quote(string: object) -> str:
    """Return a double-quoted TOML string for a key or value."""
    key: str
    key = str(string)
    key.encode("utf-8")  # Reject surrogate code points
    return json.dumps(key, ensure_ascii=False).replace("\x7f", r"\u007f")
