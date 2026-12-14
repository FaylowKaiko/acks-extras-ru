#!/usr/bin/env python3
"""Report translation coverage by namespace and review plural keys.

Usage:
    python3 tools/report.py [--plural]
"""
from __future__ import annotations

import argparse
import json
import re
from collections import OrderedDict
from pathlib import Path

from upstream import module_dir

ROOT = Path(__file__).resolve().parents[1]
SOURCE = module_dir() / "lang" / "en.json"
TARGET = ROOT / "lang" / "ru.json"

PLURAL_SUFFIX = re.compile(r"\.(one|few|many|other)$")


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
    parser = argparse.ArgumentParser()
    parser.add_argument("--plural", action="store_true", help="list plural keys")
    args = parser.parse_args()

    source = load(SOURCE)
    target = load(TARGET) if TARGET.exists() else OrderedDict()

    groups: dict[str, list[int]] = {}
    for key in source:
        namespace = key.split(".", 1)[0]
        stats = groups.setdefault(namespace, [0, 0])
        stats[0] += 1
        if key in target:
            stats[1] += 1

    print(f"{'namespace':<24} {'done':>6} {'total':>6} {'%':>7}")
    for namespace, (total, done) in sorted(
        groups.items(), key=lambda item: (-(item[1][1] / item[1][0]), item[0])
    ):
        print(f"{namespace:<24} {done:>6} {total:>6} {done / total:>6.1%}")
    print(
        f"{'ALL':<24} {len(target):>6} {len(source):>6} "
        f"{len(target) / len(source):>6.1%}"
    )

    literal_keys = [k for k in target if k not in source]
    print(f"\nliteral label keys: {len(literal_keys)}")

    if args.plural:
        print("\nplural keys:")
        for key in sorted(source):
            if not PLURAL_SUFFIX.search(key):
                continue
            print(f"  {key}\n    en: {source[key]}\n    ru: {target.get(key, '<missing>')}")


if __name__ == "__main__":
    main()
