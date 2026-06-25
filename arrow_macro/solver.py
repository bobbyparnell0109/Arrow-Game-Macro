"""Core puzzle solver for *Arrows - Puzzle Escape*.

Game model
----------
The board is a grid. Each cell is either empty or holds an arrow tile that
points up, down, left or right. Tapping a tile launches it in the direction it
points; the tile leaves the board (and is removed) **only if every cell between
it and the board edge in that direction is empty**. If the path is blocked the
tap does nothing, so you must remove the blockers first. A level is solved when
the board is empty.

Some tiles are "stacked" and need to be tapped ``count`` times before they
clear. The path only has to be clear for the tile to launch; because the other
tiles don't move while you tap a stack, a clear path stays clear for all
``count`` taps.

Why a greedy solver is correct and complete
-------------------------------------------
Removing a tile can only *empty* cells, so it can only ever turn a blocked path
into a clear one -- it can never block a path that was previously clear.
"Removability" is therefore monotonic: once a tile becomes removable it stays
removable. Consequently the order in which we remove currently-removable tiles
does not affect whether the board can be cleared. Repeatedly removing every
unblocked tile will clear any solvable board, and if we ever reach a state with
tiles left but nothing removable, no other ordering could have helped -- the
level is genuinely unsolvable (e.g. two arrows pointing into each other).

This module is pure logic with no I/O, so it is fully unit-testable.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional, Tuple

Pos = Tuple[int, int]  # (row, col)


class Direction(Enum):
    UP = (-1, 0)
    DOWN = (1, 0)
    LEFT = (0, -1)
    RIGHT = (0, 1)

    @property
    def delta(self) -> Pos:
        return self.value

    @classmethod
    def from_str(cls, s: str) -> "Direction":
        key = s.strip().upper()
        aliases = {
            "U": "UP", "^": "UP", "N": "UP",
            "D": "DOWN", "V": "DOWN", "S": "DOWN",
            "L": "LEFT", "<": "LEFT", "W": "LEFT",
            "R": "RIGHT", ">": "RIGHT", "E": "RIGHT",
        }
        key = aliases.get(key, key)
        return cls[key]

    @property
    def symbol(self) -> str:
        return {"UP": "^", "DOWN": "v", "LEFT": "<", "RIGHT": ">"}[self.name]


@dataclass
class Tile:
    direction: Direction
    count: int = 1  # number of taps needed to fully clear a stacked tile


@dataclass
class Board:
    rows: int
    cols: int
    tiles: Dict[Pos, Tile] = field(default_factory=dict)

    # ------------------------------------------------------------------ build
    @classmethod
    def from_grid(cls, grid: List[List[Optional[str]]]) -> "Board":
        """Build a board from a 2D list of direction symbols.

        Each entry is a direction string (``"U"``, ``">"`` ...) or a falsy value
        (``None`` / ``""`` / ``"."``) for an empty cell. An optional stack count
        can be appended, e.g. ``"R3"`` for a right arrow tapped three times.
        """
        rows = len(grid)
        cols = max((len(r) for r in grid), default=0)
        board = cls(rows=rows, cols=cols)
        for r, line in enumerate(grid):
            for c, cell in enumerate(line):
                if not cell or str(cell).strip() in (".", "_", "-"):
                    continue
                text = str(cell).strip()
                count = 1
                # split trailing digits as the stack count
                i = len(text)
                while i > 0 and text[i - 1].isdigit():
                    i -= 1
                if i < len(text):
                    count = int(text[i:])
                    text = text[:i]
                board.tiles[(r, c)] = Tile(Direction.from_str(text), count)
        return board

    @classmethod
    def from_text(cls, text: str) -> "Board":
        """Parse a whitespace-separated text board (one row per line)."""
        grid: List[List[Optional[str]]] = []
        for line in text.strip("\n").splitlines():
            line = line.strip()
            if not line:
                continue
            grid.append(line.split())
        return cls.from_grid(grid)

    # ------------------------------------------------------------------ logic
    def is_removable(self, pos: Pos, tiles: Optional[Dict[Pos, Tile]] = None) -> bool:
        tiles = self.tiles if tiles is None else tiles
        tile = tiles.get(pos)
        if tile is None:
            return False
        dr, dc = tile.direction.delta
        r, c = pos
        r, c = r + dr, c + dc
        while 0 <= r < self.rows and 0 <= c < self.cols:
            if (r, c) in tiles:
                return False
            r, c = r + dr, c + dc
        return True

    def render(self, tiles: Optional[Dict[Pos, Tile]] = None) -> str:
        tiles = self.tiles if tiles is None else tiles
        out = []
        for r in range(self.rows):
            row = []
            for c in range(self.cols):
                t = tiles.get((r, c))
                if t is None:
                    row.append(" .")
                else:
                    sym = t.direction.symbol
                    row.append(f"{t.count if t.count > 1 else ' '}{sym}")
            out.append(" ".join(row))
        return "\n".join(out)


@dataclass
class Solution:
    solved: bool
    taps: List[Pos]  # board positions to tap, in order (stacks expanded)
    order: List[Pos]  # unique tiles in removal order (one entry per tile)
    remaining: Dict[Pos, Tile]  # leftover tiles if not fully solved


def solve(board: Board) -> Solution:
    """Compute a tap sequence that clears the board.

    Uses the greedy strategy justified in the module docstring. Returns a
    :class:`Solution`; ``solved`` is ``False`` (with ``remaining`` populated)
    when the board cannot be cleared under this model.
    """
    tiles: Dict[Pos, Tile] = dict(board.tiles)
    taps: List[Pos] = []
    order: List[Pos] = []

    progress = True
    while tiles and progress:
        progress = False
        # Deterministic scan order: top-to-bottom, left-to-right.
        for pos in sorted(tiles.keys()):
            if board.is_removable(pos, tiles):
                tile = tiles.pop(pos)
                taps.extend([pos] * max(1, tile.count))
                order.append(pos)
                progress = True

    return Solution(
        solved=not tiles,
        taps=taps,
        order=order,
        remaining=dict(tiles),
    )
