#!/usr/bin/env python3
"""Validate work/literal-labels.json against work/literal-candidates.json.

Usage:
    python3 tools/check_literals.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CANDIDATES = ROOT / "work" / "literal-candidates.json"
LABELS = ROOT / "work" / "literal-labels.json"


def main() -> None:
    if not LABELS.exists():
        print(f"missing {LABELS}")
        raise SystemExit(1)

    candidates = json.loads(CANDIDATES.read_text(encoding="utf-8"))
    expected = {row["value"] for row in candidates}
    labels = json.loads(LABELS.read_text(encoding="utf-8"))

    missing = sorted(expected - set(labels))
    extra = sorted(set(labels) - expected)
    dotted = [key for key in labels if "." in key]
    empty = [key for key, value in labels.items() if not isinstance(value, str) or not value.strip()]

    print(f"candidates: {len(expected)}")
    print(f"labels: {len(labels)}")
    print(f"missing: {len(missing)}")
    for key in missing[:40]:
        print("  -", repr(key))
    print(f"extra: {len(extra)}")
    for key in extra[:40]:
        print("  +", repr(key))
    print(f"keys containing a dot: {len(dotted)}")
    for key in dotted[:20]:
        print("  .", repr(key))
    print(f"empty translations: {len(empty)}")
    for key in empty[:20]:
        print("  !", repr(key))

    if missing or extra or dotted or empty:
        sys.exit(1)
    print("OK")


if __name__ == "__main__":
    main()
