#!/usr/bin/env python3
"""Simulate Foundry's expandObject and ensure every dotted key resolves.

Foundry loads a language file and calls `foundry.utils.expandObject(json)`, which
splits every dotted key into nested objects.  This script checks that the
operation is lossless for lang/ru.json: no key is shadowed by a prefix and every
translated leaf can be read back by its dotted path.

Usage:
    python3 tools/test_expand.py
"""
from __future__ import annotations

import json
import sys
from collections import OrderedDict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "lang" / "ru.json"


def expand(obj):
    """Minimal port of foundry.utils.expandObject."""
    out = {}
    for key, value in obj.items():
        if isinstance(value, dict):
            value = expand(value)
        parts = key.split(".")
        cursor = out
        for part in parts[:-1]:
            nxt = cursor.get(part)
            if not isinstance(nxt, dict):
                nxt = {}
                cursor[part] = nxt
            cursor = nxt
        cursor[parts[-1]] = value
    return out


def get(obj, path):
    cursor = obj
    for part in path.split("."):
        if not isinstance(cursor, dict) or part not in cursor:
            return None
        cursor = cursor[part]
    return cursor


def main() -> None:
    raw = json.loads(TARGET.read_text(encoding="utf-8"), object_pairs_hook=OrderedDict)
    expanded = expand(raw)
    failed = []
    for key, value in raw.items():
        got = get(expanded, key)
        if got != value:
            failed.append(key)
    print(f"keys: {len(raw)}")
    print(f"lost or shadowed: {len(failed)}")
    for key in failed[:20]:
        print("  -", key)
    if failed:
        sys.exit(1)
    print("OK")


if __name__ == "__main__":
    main()
