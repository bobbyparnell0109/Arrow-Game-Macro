"""macOS backend driving the iPhone through **iPhone Mirroring**.

This is the non-jailbreak way to automate a real iPhone game. On macOS 15
(Sequoia) or newer, open the **iPhone Mirroring** app, start the game on the
mirrored phone, then let this backend screenshot the mirror window and click it
-- those clicks are forwarded to the iPhone as taps.

Coordinates in the calibration are pixel positions *inside the captured
screenshot*; this backend offsets them by the mirror window's position on the
Mac desktop before clicking.

Requirements:
* macOS with iPhone Mirroring set up and the game visible.
* ``cliclick`` for synthetic clicks: ``brew install cliclick``.
* Screen Recording + Accessibility permission for your terminal app.
"""

from __future__ import annotations

import subprocess
from typing import Tuple

from .base import Backend


class MacMirrorBackend(Backend):
    name = "macos_mirror"

    def __init__(self, window_origin: Tuple[int, int] = (0, 0)):
        # Desktop pixel offset of the mirror window's top-left corner. Capture a
        # full-screen screenshot during calibration so this stays (0, 0), or set
        # it to the window origin if you crop to the window.
        self.window_origin = window_origin
        self._check()

    def _check(self) -> None:
        try:
            subprocess.run(["cliclick", "-V"], capture_output=True, timeout=5)
        except FileNotFoundError as exc:
            raise RuntimeError(
                "cliclick not found. Install with `brew install cliclick`."
            ) from exc

    def capture(self, out_path: str) -> str:
        # -x: no capture sound. Captures the full main display.
        result = subprocess.run(
            ["screencapture", "-x", out_path],
            capture_output=True, timeout=15,
        )
        if result.returncode != 0:
            raise RuntimeError(
                "screencapture failed -- grant Screen Recording permission to "
                f"your terminal. {result.stderr.decode(errors='ignore')}"
            )
        return out_path

    def tap(self, x: int, y: int) -> None:
        ox, oy = self.window_origin
        subprocess.run(
            ["cliclick", f"c:{int(x) + ox},{int(y) + oy}"],
            check=True, capture_output=True, timeout=10,
        )
