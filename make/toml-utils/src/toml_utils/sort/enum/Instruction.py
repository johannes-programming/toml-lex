"""Define the supported TOML sorting instructions."""

from __future__ import annotations

__all__: list[str] = ["Instruction"]

import enum


class Instruction(enum.Enum):
    """Represent ascending and descending sorting instructions."""

    SORT = False
    SORT_REVERSE = True
