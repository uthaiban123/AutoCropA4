"""Register / unregister the Windows right-click "Auto Crop" menu.

Writes to HKEY_CURRENT_USER (no admin rights required) under
``SystemFileAssociations`` so the entry appears for image files only.

The command target is auto-detected:
  * frozen build  -> the AutoCrop.exe itself
  * source/dev    -> pythonw.exe -m autocrop.cli  (no console window)

On Windows 11 the entry lives under "Show more options" (Shift+F10),
which is the normal behavior for classic context-menu handlers.
"""

from __future__ import annotations

import os
import sys

EXTENSIONS = (".jpg", ".jpeg", ".png")

# Each menu entry: registry subkey -> (display label, extra CLI args).
MENU_ENTRIES = {
    "AutoCrop": ("Auto Crop", []),
    "AutoCropScan": ("Auto Crop + Scan", ["--scan", "color"]),
}


def _is_frozen() -> bool:
    return getattr(sys, "frozen", False)


def _icon_path() -> str | None:
    """Locate an icon for the menu entry, if bundled/available."""
    if _is_frozen():
        candidate = os.path.join(os.path.dirname(sys.executable), "assets", "icon.ico")
        # PyInstaller one-file extracts data under sys._MEIPASS at runtime.
        meipass = getattr(sys, "_MEIPASS", None)
        if meipass:
            bundled = os.path.join(meipass, "assets", "icon.ico")
            if os.path.isfile(bundled):
                return sys.executable  # use the exe's own embedded icon
        return sys.executable if os.path.isfile(sys.executable) else candidate
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    candidate = os.path.join(here, "assets", "icon.ico")
    return candidate if os.path.isfile(candidate) else None


def _command(extra_args: list[str]) -> str:
    """Build the registry command string ending in a "%1" argument."""
    extra = (" " + " ".join(extra_args)) if extra_args else ""
    if _is_frozen():
        return f'"{sys.executable}"{extra} "%1"'
    pythonw = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
    runner = pythonw if os.path.isfile(pythonw) else sys.executable
    return f'"{runner}" -m autocrop.cli{extra} "%1"'


def _shell_key(ext: str, menu_key: str) -> str:
    return rf"Software\Classes\SystemFileAssociations\{ext}\shell\{menu_key}"


def register() -> None:
    import winreg

    icon = _icon_path()
    for ext in EXTENSIONS:
        for menu_key, (label, extra_args) in MENU_ENTRIES.items():
            base = _shell_key(ext, menu_key)
            with winreg.CreateKey(winreg.HKEY_CURRENT_USER, base) as key:
                winreg.SetValueEx(key, None, 0, winreg.REG_SZ, label)
                if icon:
                    winreg.SetValueEx(key, "Icon", 0, winreg.REG_SZ, icon)
            with winreg.CreateKey(winreg.HKEY_CURRENT_USER, base + r"\command") as cmd_key:
                winreg.SetValueEx(cmd_key, None, 0, winreg.REG_SZ, _command(extra_args))


def unregister() -> None:
    import winreg

    for ext in EXTENSIONS:
        for menu_key in MENU_ENTRIES:
            base = _shell_key(ext, menu_key)
            for sub in (base + r"\command", base):
                try:
                    winreg.DeleteKey(winreg.HKEY_CURRENT_USER, sub)
                except FileNotFoundError:
                    pass


if __name__ == "__main__":
    action = sys.argv[1] if len(sys.argv) > 1 else "install"
    if action in ("install", "register"):
        register()
        print("Installed 'Auto Crop' context menu.")
    elif action in ("uninstall", "unregister"):
        unregister()
        print("Removed 'Auto Crop' context menu.")
    else:
        print("Usage: python -m autocrop.install [install|uninstall]")
        raise SystemExit(2)
