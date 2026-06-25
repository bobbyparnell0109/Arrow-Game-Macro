"""Backend interface: capture the screen and send taps.

A backend is the only platform-specific piece. Everything else (vision, solver)
works on plain images and grid coordinates, so adding a new device target means
implementing just these two methods.
"""

from __future__ import annotations

import abc


class Backend(abc.ABC):
    name = "base"

    @abc.abstractmethod
    def capture(self, out_path: str) -> str:
        """Grab the current screen to ``out_path`` and return the path."""

    @abc.abstractmethod
    def tap(self, x: int, y: int) -> None:
        """Tap the device at pixel ``(x, y)``."""

    def close(self) -> None:  # optional cleanup hook
        pass
