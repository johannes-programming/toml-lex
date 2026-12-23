"""Define wildcard selectors for TOML sorting."""

from __future__ import annotations

__all__: list[str] = ["Selector"]

import enum


class Selector(enum.Enum):
    """Represent wildcard selectors for table keys and list indices."""

    ALL_KEYS = enum.auto()
    ALL_INDICES = enum.auto()
