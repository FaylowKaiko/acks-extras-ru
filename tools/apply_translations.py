#!/usr/bin/env python3
"""Apply a key -> translation map to work/translated parts.

Translation work usually arrives as a flat JSON object keyed by the English
language keys.  This script finds the part that owns each key and writes the
value there, keeping the part's key order.  Unknown keys are reported instead of
being silently added.

Usage:
    python3 tools/apply_translations.py /tmp/new-keys.json
    python3 tools/apply_translations.py /tmp/new-keys.json --check
"""
from __future__ import annotations

import argparse
import json
from collections import OrderedDict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE_DIR = ROOT / "work" / "source"
TRANSLATED_DIR = ROOT / "work" / "translated"


def read(path: Path) -> OrderedDict[str, str]:
    return json.loads(
        path.read_text(encoding="utf-8"), object_pairs_hook=OrderedDict
    )


def write(path: Path, payload: OrderedDict[str, str]) -> None:
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("translations", help="flat JSON object key -> Russian text")
    parser.add_argument(
        "--check", action="store_true", help="only report what would change"
    )
    args = parser.parse_args()

    updates = read(Path(args.translations))
    key_to_part: dict[str, str] = {}
    for path in sorted(SOURCE_DIR.glob("*.json")):
        for key in read(path):
            key_to_part[key] = path.name

    unknown = [key for key in updates if key not in key_to_part]
    if unknown:
        print(f"unknown keys: {len(unknown)}")
        for key in unknown[:20]:
            print("  ?", key)

    by_part: dict[str, dict[str, str]] = {}
    for key, value in updates.items():
        part = key_to_part.get(key)
        if part:
            by_part.setdefault(part, {})[key] = value

    applied = 0
    created = 0
    for part, values in sorted(by_part.items()):
        path = TRANSLATED_DIR / part
        payload = read(path) if path.exists() else OrderedDict()
        was_empty = not payload
        for key, value in values.items():
            if key not in payload:
                created += 1
            payload[key] = value
            applied += 1
        if not args.check:
            write(path, payload)
        if was_empty:
            print(f"  new translated part: {part}")

    print(f"applied: {applied} value(s) in {len(by_part)} part(s)")
    if created:
        print(f"added keys: {created}")
    if not args.check:
        print("written")


if __name__ == "__main__":
    main()
