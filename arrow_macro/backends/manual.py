"""Manual / dry-run backend.

Captures nothing live; instead it serves a fixed screenshot you provide and
prints the taps it *would* perform. Useful for:

* Testing the vision + solver pipeline on a saved screenshot.
* Playing on an unsupported device: the bot tells you the exact tap order and
  you perform the taps yourself.
"""

from __future__ import annotations

import shutil

from .base import Backend


class ManualBackend(Backend):
    name = "manual"

    def __init__(self, screenshot: str | None = None):
        self.screenshot = screenshot
        self.taps: list[tuple[int, int]] = []

    def capture(self, out_path: str) -> str:
        if not self.screenshot:
            raise RuntimeError(
                "ManualBackend needs a screenshot path (pass --screenshot)."
            )
        if self.screenshot != out_path:
            shutil.copy(self.screenshot, out_path)
        return out_path

    def tap(self, x: int, y: int) -> None:
        self.taps.append((x, y))
        print(f"  tap ({x}, {y})")
