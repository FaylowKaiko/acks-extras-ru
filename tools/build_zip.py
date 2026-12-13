#!/usr/bin/env python3
"""Build a Foundry-installable ZIP of the Russian language module.

Usage:
    python3 tools/build_zip.py
"""
from __future__ import annotations

import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
ZIP = DIST / "acks-extras-ru.zip"

INCLUDE = [
    "module.json",
    "README.md",
    "CHANGELOG.md",
    "LICENSE",
    "lang",
    "scripts",
]


def main() -> None:
    DIST.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(ZIP, "w", zipfile.ZIP_DEFLATED) as archive:
        for name in INCLUDE:
            path = ROOT / name
            if not path.exists():
                print(f"skip missing {name}")
                continue
            if path.is_dir():
                for child in sorted(path.rglob("*")):
                    if child.is_file():
                        archive.write(child, child.relative_to(ROOT).as_posix())
            else:
                archive.write(path, name)
    print(f"Wrote {ZIP} ({ZIP.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
