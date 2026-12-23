"""Expose the TOML sorting interface."""

from __future__ import annotations

__all__: list[str] = ["Instruction", "Selector", "main", "parse_args", "run"]

from .core.main import main
from .core.parse_args import parse_args
from .core.run import run
from .enum.Instruction import Instruction
from .enum.Selector import Selector
