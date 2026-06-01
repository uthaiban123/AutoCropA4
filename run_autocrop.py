"""PyInstaller entry script. Keeps the package importable as `autocrop`."""

from autocrop.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
