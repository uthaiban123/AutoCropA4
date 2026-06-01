"""Command-line / context-menu entry point for AutoCrop.

Usage:
    AutoCrop.exe <image>           crop a single image
    AutoCrop.exe --register        install the right-click "Auto Crop" menu
    AutoCrop.exe --unregister      remove the right-click menu

When invoked with an image path (the right-click flow), success and failure
are reported through a Windows MessageBox since there is no console.
"""

from __future__ import annotations

import argparse
import os
import sys

from . import __version__
from .core import auto_crop, AutoCropError
from . import notify


def _run_crop(path: str, quiet: bool, scan: str | None) -> int:
    try:
        out = auto_crop(path, scan=scan)
    except AutoCropError as exc:
        if not quiet:
            notify.error(str(exc))
        else:
            print(f"Error: {exc}", file=sys.stderr)
        return 1
    except Exception as exc:  # noqa: BLE001
        msg = f"Unexpected error: {exc}"
        if not quiet:
            notify.error(msg)
        else:
            print(msg, file=sys.stderr)
        return 1

    message = f"Saved cropped image:\n{os.path.basename(out)}"
    if not quiet:
        notify.info(message)
    else:
        print(out)
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="AutoCrop",
        description="Auto-crop a document from a photo (jpg/png).",
    )
    parser.add_argument("image", nargs="?", help="path to the image to crop")
    parser.add_argument(
        "--scan", nargs="?", const="color", default=None,
        choices=["color", "gray", "bw"],
        help="apply a scanner-style look after cropping (default look: color)",
    )
    parser.add_argument("--register", action="store_true", help="install right-click menu")
    parser.add_argument("--unregister", action="store_true", help="remove right-click menu")
    parser.add_argument(
        "-q", "--quiet", action="store_true",
        help="print to stdout/stderr instead of showing a MessageBox",
    )
    parser.add_argument("--version", action="version", version=f"AutoCrop {__version__}")
    args = parser.parse_args(argv)

    if args.register or args.unregister:
        from . import install

        try:
            if args.register:
                install.register()
                notify.info("Right-click 'Auto Crop' menu installed.")
            else:
                install.unregister()
                notify.info("Right-click 'Auto Crop' menu removed.")
        except Exception as exc:  # noqa: BLE001
            notify.error(f"Failed to update context menu: {exc}")
            return 1
        return 0

    if not args.image:
        parser.print_help()
        return 2

    return _run_crop(args.image, args.quiet, args.scan)


if __name__ == "__main__":
    raise SystemExit(main())
