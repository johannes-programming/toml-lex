"""..."""

from __future__ import annotations

__all__: list[str] = ["join", "quote"]

import json
from typing import TYPE_CHECKING, Any, TypeVar, overload

if TYPE_CHECKING:
    Default = TypeVar("Default")
    from collections import abc


@overload
def join(keys: abc.Iterable[object], default: None = None) -> str | None:
    """..."""


@overload
def join(keys: abc.Iterable[object], default: Default) -> str | Default:
    """..."""


def join(keys: abc.Iterable[object], default: Any = None) -> Any:
    """Join quoted keys or return the default for an empty iterable."""
    return ".".join(map(quote, keys)) or default


def quote(string: object) -> str:
    """Return a double-quoted TOML string for a key or value."""
    key: str
    key = str(string)
    key.encode("utf-8")  # Reject surrogate code points
    return json.dumps(key, ensure_ascii=False).replace("\x7f", r"\u007f")
