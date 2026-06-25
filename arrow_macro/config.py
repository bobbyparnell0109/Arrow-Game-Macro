"""Calibration / configuration for mapping the on-screen board to a grid.

The geometry here is what lets the bot translate a solved board position
``(row, col)`` into a pixel ``(x, y)`` to tap. You produce it once per device
with ``run.py calibrate`` (or by hand) and reuse it for every level.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from typing import List, Optional, Tuple


@dataclass
class Calibration:
    # Board geometry in screen pixels.
    rows: int
    cols: int
    # Top-left pixel of the top-left cell's *center grid*, and cell pitch.
    origin_x: int
    origin_y: int
    cell_w: float
    cell_h: float

    # Region of the screenshot containing the playable board (x, y, w, h).
    # Used by the vision module to crop before detecting tiles.
    board_box: Optional[Tuple[int, int, int, int]] = None

    # Timing (seconds).
    tap_delay: float = 0.25      # pause between taps within a level
    level_delay: float = 1.5     # pause after clearing, before next level

    # Optional pixel coordinate to tap to advance to the next level
    # (e.g. a "Next" button). If None the bot just re-reads the screen.
    next_button: Optional[Tuple[int, int]] = None

    # Template image filenames (in the templates dir) for each direction.
    templates: dict = field(default_factory=lambda: {
        "UP": "up.png",
        "DOWN": "down.png",
        "LEFT": "left.png",
        "RIGHT": "right.png",
    })

    def cell_center(self, row: int, col: int) -> Tuple[int, int]:
        """Pixel center of a board cell."""
        x = int(round(self.origin_x + col * self.cell_w + self.cell_w / 2))
        y = int(round(self.origin_y + row * self.cell_h + self.cell_h / 2))
        return x, y

    def all_centers(self) -> List[List[Tuple[int, int]]]:
        return [[self.cell_center(r, c) for c in range(self.cols)]
                for r in range(self.rows)]

    # ---------------------------------------------------------------- io
    def save(self, path: str) -> None:
        with open(path, "w") as fh:
            json.dump(asdict(self), fh, indent=2)

    @classmethod
    def load(cls, path: str) -> "Calibration":
        with open(path) as fh:
            data = json.load(fh)
        for key in ("board_box", "next_button"):
            if data.get(key) is not None:
                data[key] = tuple(data[key])
        return cls(**data)
