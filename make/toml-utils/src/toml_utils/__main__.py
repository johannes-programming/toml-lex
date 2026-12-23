"""Run the TOML utilities as a module."""

from __future__ import annotations

__all__: list[str] = []

import sys

from toml_utils import main

if __name__ == "__main__":
    sys.exit(main())
