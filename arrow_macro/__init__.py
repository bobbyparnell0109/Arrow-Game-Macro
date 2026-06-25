"""arrow_macro: read, solve and auto-play *Arrows - Puzzle Escape* levels."""

from .solver import Board, Direction, Tile, Solution, solve
from .config import Calibration

__all__ = ["Board", "Direction", "Tile", "Solution", "solve", "Calibration"]
__version__ = "0.1.0"
