#!/usr/bin/env python3
"""Locate the original ACKS Extras module the pack translates.

The language pack never ships or edits the original module: its files are
read-only input.  Resolution order:

1. ``$ACKS_EXTRAS_DIR``, when set;
2. ``module/`` inside this repository (the historical layout);
3. ``module/`` beside this repository;
4. any sibling directory holding a ``module.json`` whose ``id`` is
   ``acks-extras`` (for example ``acks-extras-ru old/module``).
"""
from __future__ import annotations

import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

MODULE_ID = "acks-extras"


def _is_module(path: Path) -> bool:
    manifest = path / "module.json"
    lang = path / "lang" / "en.json"
    if not manifest.is_file() or not lang.is_file():
        return False
    try:
        return json.loads(manifest.read_text(encoding="utf-8")).get("id") == MODULE_ID
    except (OSError, ValueError):
        return False


def module_dir() -> Path:
    """The original module's directory, or exit with a clear message."""
    env = os.environ.get("ACKS_EXTRAS_DIR")
    candidates: list[Path] = []
    if env:
        candidates.append(Path(env).expanduser())
    candidates += [
        ROOT / "module",
        ROOT.parent / "module",
    ]

    for path in candidates:
        if _is_module(path):
            return path

    # Look one level around the repository for a named upstream checkout.
    for parent in (ROOT, ROOT.parent):
        if not parent.is_dir():
            continue
        for child in sorted(parent.iterdir()):
            if child.is_dir() and _is_module(child):
                return child
            nested = child / "module"
            if child.is_dir() and _is_module(nested):
                return nested

    raise SystemExit(
        "Cannot find the original acks-extras module. Set ACKS_EXTRAS_DIR to "
        "the directory containing its module.json and lang/en.json."
    )


if __name__ == "__main__":
    print(module_dir())
