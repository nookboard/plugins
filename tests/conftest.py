"""Finds tools/, which finds the core next to this repository."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "tools"))

import core  # noqa: E402, F401
