"""Input/capture backends. Import lazily so a missing platform dependency
(e.g. no adb) doesn't break unrelated backends."""

from __future__ import annotations

from .base import Backend


def get_backend(name: str, **kwargs) -> Backend:
    name = name.lower()
    if name == "android":
        from .android import AndroidBackend
        return AndroidBackend(**kwargs)
    if name in ("macos", "macos_mirror", "mirror"):
        from .macos_mirror import MacMirrorBackend
        return MacMirrorBackend(**kwargs)
    if name in ("manual", "dryrun", "dry-run"):
        from .manual import ManualBackend
        return ManualBackend(**kwargs)
    raise ValueError(f"Unknown backend: {name!r} (android|macos_mirror|manual)")


__all__ = ["Backend", "get_backend"]
