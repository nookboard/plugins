"""Finds the core next to this repository, also if it is not installed."""

import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parents[2] / "core"))
