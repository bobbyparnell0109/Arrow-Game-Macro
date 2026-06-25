"""Orchestration loop: capture -> read board -> solve -> tap -> next level."""

from __future__ import annotations

import os
import time
from dataclasses import dataclass
from typing import Optional

from .backends.base import Backend
from .config import Calibration
from .solver import Board, solve
from . import vision


@dataclass
class PlayResult:
    levels_played: int
    levels_solved: int


class Bot:
    def __init__(
        self,
        backend: Backend,
        calib: Calibration,
        templates_dir: Optional[str] = None,
        work_dir: str = ".arrow_macro_tmp",
        verbose: bool = True,
    ):
        self.backend = backend
        self.calib = calib
        self.templates_dir = templates_dir
        self.work_dir = work_dir
        self.verbose = verbose
        os.makedirs(work_dir, exist_ok=True)

    def _log(self, *args) -> None:
        if self.verbose:
            print(*args, flush=True)

    def read_board(self, shot_path: Optional[str] = None) -> Board:
        shot = shot_path or os.path.join(self.work_dir, "screen.png")
        if shot_path is None:
            self.backend.capture(shot)
        return vision.detect_board(shot, self.calib, self.templates_dir)

    def solve_current(self, shot_path: Optional[str] = None):
        board = self.read_board(shot_path)
        solution = solve(board)
        return board, solution

    def play_level(self) -> bool:
        """Read, solve and tap out a single level. Returns True if solved."""
        board, solution = self.solve_current()
        self._log("Board:\n" + board.render())
        if not board.tiles:
            self._log("  (empty board -- nothing to do)")
            return False
        if not solution.solved:
            self._log(f"  Could not fully solve: {len(solution.remaining)} tile(s) "
                      "left. Leaving level untouched.")
            return False
        self._log(f"  Solved in {len(solution.order)} moves, "
                  f"{len(solution.taps)} taps.")
        for (r, c) in solution.taps:
            x, y = self.calib.cell_center(r, c)
            self.backend.tap(x, y)
            time.sleep(self.calib.tap_delay)
        return True

    def play(self, max_levels: int = 50) -> PlayResult:
        """Play up to ``max_levels`` levels back to back."""
        played = solved = 0
        for i in range(max_levels):
            self._log(f"\n=== Level {i + 1} ===")
            played += 1
            ok = self.play_level()
            if ok:
                solved += 1
            else:
                self._log("Stopping: level not solvable from the current screen.")
                break
            time.sleep(self.calib.level_delay)
            if self.calib.next_button:
                self.backend.tap(*self.calib.next_button)
                time.sleep(self.calib.level_delay)
        return PlayResult(levels_played=played, levels_solved=solved)
