#!/usr/bin/env python3
"""Compare a new upstream en.json with the snapshot used for this translation.

Usage:
    python3 tools/sync_upstream.py /path/to/new/en.json
"""
from __future__ import annotations

import json
import sys
from collections import OrderedDict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT = ROOT / "work" / "en.snapshot.json"
CURRENT = ROOT / "lang" / "ru.json"


def flatten(value, prefix=""):
    if isinstance(value, dict):
        for key, item in value.items():
            yield from flatten(item, f"{prefix}.{key}" if prefix else key)
    else:
        yield prefix, value


def load(path: Path) -> OrderedDict[str, str]:
    raw = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=OrderedDict)
    return OrderedDict((k, str(v)) for k, v in flatten(raw))


def main() -> None:
    if len(sys.argv) != 2:
        print(__doc__)
        raise SystemExit(2)
    new_path = Path(sys.argv[1])
    old = load(SNAPSHOT)
    new = load(new_path)
    translated = load(CURRENT) if CURRENT.exists() else OrderedDict()

    added = [k for k in new if k not in old]
    removed = [k for k in old if k not in new]
    changed = [k for k in new if k in old and new[k] != old[k]]
    untranslated = [k for k in new if k not in translated]
    stale = [k for k in translated if k not in new]

    print(f"new keys: {len(added)}")
    for key in added[:40]:
        print("  +", key, "=", new[key][:80])
    print(f"removed keys: {len(removed)}")
    for key in removed[:40]:
        print("  -", key)
    print(f"changed English values: {len(changed)}")
    for key in changed[:40]:
        print("  ~", key)
    print(f"untranslated in new file: {len(untranslated)}")
    for key in untranslated[:40]:
        print("  ?", key)
    print(f"stale translations: {len(stale)}")
    for key in stale[:40]:
        print("  x", key)


if __name__ == "__main__":
    main()
