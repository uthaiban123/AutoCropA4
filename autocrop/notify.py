"""Lightweight user notifications.

When the app runs from the right-click menu (via pythonw / a windowed .exe)
there is no console, so feedback is shown with a native Windows MessageBox.
Falls back to stdout on non-Windows or if the API is unavailable.
"""

from __future__ import annotations

import sys

_MB_OK = 0x0
_MB_ICONINFORMATION = 0x40
_MB_ICONERROR = 0x10


def _message_box(title: str, text: str, flags: int) -> None:
    try:
        import ctypes

        ctypes.windll.user32.MessageBoxW(None, text, title, flags)
    except Exception:  # noqa: BLE001 - notifications must never crash the app
        stream = sys.stderr if flags & _MB_ICONERROR else sys.stdout
        print(f"{title}: {text}", file=stream)


def info(text: str, title: str = "Auto Crop") -> None:
    _message_box(title, text, _MB_OK | _MB_ICONINFORMATION)


def error(text: str, title: str = "Auto Crop - Error") -> None:
    _message_box(title, text, _MB_OK | _MB_ICONERROR)
