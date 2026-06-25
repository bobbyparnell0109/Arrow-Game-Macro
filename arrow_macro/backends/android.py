"""Android backend via ADB.

Works against a physical Android phone (USB debugging on) or an emulator such as
BlueStacks / Google Play Games / Android Studio AVD running the Android build of
the game. This is the most reliable, fully-scriptable target.

Requirements: the ``adb`` command on PATH and an authorised device
(``adb devices`` shows it).
"""

from __future__ import annotations

import subprocess

from .base import Backend


class AndroidBackend(Backend):
    name = "android"

    def __init__(self, serial: str | None = None):
        self.serial = serial
        self._base = ["adb"] + (["-s", serial] if serial else [])
        self._check()

    def _check(self) -> None:
        try:
            out = subprocess.run(
                self._base + ["get-state"],
                capture_output=True, text=True, timeout=10,
            )
        except (FileNotFoundError, subprocess.TimeoutExpired) as exc:
            raise RuntimeError(
                "adb not available or no device. Install platform-tools and run "
                "`adb devices` to confirm a device is attached."
            ) from exc
        if "device" not in out.stdout:
            raise RuntimeError(
                f"ADB device not ready: {out.stdout.strip() or out.stderr.strip()}"
            )

    def capture(self, out_path: str) -> str:
        # exec-out avoids CRLF translation issues; write raw PNG bytes.
        result = subprocess.run(
            self._base + ["exec-out", "screencap", "-p"],
            capture_output=True, timeout=30,
        )
        if result.returncode != 0 or not result.stdout:
            raise RuntimeError(f"screencap failed: {result.stderr.decode(errors='ignore')}")
        with open(out_path, "wb") as fh:
            fh.write(result.stdout)
        return out_path

    def tap(self, x: int, y: int) -> None:
        subprocess.run(
            self._base + ["shell", "input", "tap", str(int(x)), str(int(y))],
            check=True, capture_output=True, timeout=10,
        )
