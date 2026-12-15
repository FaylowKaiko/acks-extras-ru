#!/usr/bin/env python3
"""Rebuild source and translated parts for a new upstream en.json.

A new upstream release usually inserts keys in the middle of a namespace, which
shifts the 250-key part boundaries produced by ``split.py``.  Copying files by
name would then pair a source part with the wrong translation.  This script
rebuilds every part from the new source and carries the translations over by
key, so existing work is never lost or mismatched.

It writes:

* ``work/source/*.json`` and ``work/manifest.json`` (same layout as split.py);
* ``work/translated/*.json`` with every key that already has a translation;
* ``work/en.snapshot.json`` — the new source snapshot for future diffs;
* ``work/pending.json`` — keys that still need a translation;
* ``work/changed.json`` — keys whose English text changed and whose Russian
  should be reviewed.

Usage:
    ACKS_EXTRAS_DIR=../acks-extras-upstream python3 tools/sync_parts.py
    python3 tools/sync_parts.py --snapshot /path/to/lang/en.json
"""
from __future__ import annotations

import argparse
import json
from collections import OrderedDict
from pathlib import Path

from upstream import module_dir

ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT = ROOT / "work" / "en.snapshot.json"
SOURCE_DIR = ROOT / "work" / "source"
TRANSLATED_DIR = ROOT / "work" / "translated"
MANIFEST = ROOT / "work" / "manifest.json"
PENDING = ROOT / "work" / "pending.json"
CHANGED = ROOT / "work" / "changed.json"


def flatten(value, prefix=""):
    if isinstance(value, dict):
        for key, item in value.items():
            yield from flatten(item, f"{prefix}.{key}" if prefix else key)
    else:
        yield prefix, value


def load(path: Path) -> OrderedDict[str, str]:
    raw = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=OrderedDict)
    return OrderedDict((k, str(v)) for k, v in flatten(raw))


def build_parts(data: OrderedDict[str, str], size: int):
    groups: dict[str, OrderedDict[str, str]] = OrderedDict()
    for key, value in data.items():
        groups.setdefault(key.split(".", 1)[0], OrderedDict())[key] = value
    parts: OrderedDict[str, OrderedDict[str, str]] = OrderedDict()
    for namespace, entries in groups.items():
        items = list(entries.items())
        for index, chunk in enumerate(
            (items[i : i + size] for i in range(0, len(items), size)), start=1
        ):
            parts[f"{namespace}.{index:02d}.json"] = OrderedDict(chunk)
    return parts


def write_part(path: Path, payload: OrderedDict[str, str]) -> None:
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--size", type=int, default=250, help="entries per part")
    parser.add_argument(
        "--snapshot",
        help="explicit en.json instead of the upstream module's lang/en.json",
    )
    args = parser.parse_args()

    new_path = Path(args.snapshot) if args.snapshot else module_dir() / "lang" / "en.json"
    raw_text = new_path.read_text(encoding="utf-8")
    new = load(new_path)
    old = load(SNAPSHOT) if SNAPSHOT.exists() else OrderedDict()

    translated: OrderedDict[str, str] = OrderedDict()
    for path in sorted(TRANSLATED_DIR.glob("*.json")):
        translated.update(load(path))

    parts = build_parts(new, args.size)
    key_to_part = {key: part for part, chunk in parts.items() for key in chunk}

    SOURCE_DIR.mkdir(parents=True, exist_ok=True)
    TRANSLATED_DIR.mkdir(parents=True, exist_ok=True)
    for directory in (SOURCE_DIR, TRANSLATED_DIR):
        for stale in directory.glob("*.json"):
            stale.unlink()

    counts: dict[str, int] = {}
    for name in parts:
        namespace = name[:-5].rsplit(".", 1)[0]
        counts[namespace] = counts.get(namespace, 0) + 1

    manifest = []
    for part, chunk in parts.items():
        write_part(SOURCE_DIR / part, chunk)
        kept = OrderedDict(
            (key, translated[key]) for key in chunk if key in translated
        )
        write_part(TRANSLATED_DIR / part, kept)
        namespace, index = part[:-5].rsplit(".", 1)
        chars = sum(len(str(v)) for v in chunk.values())
        manifest.append(
            {
                "part": part,
                "namespace": namespace,
                "index": int(index),
                "parts": counts[namespace],
                "keys": len(chunk),
                "chars": chars,
                "first": next(iter(chunk)),
                "last": next(reversed(chunk)),
            }
        )

    MANIFEST.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    SNAPSHOT.write_text(raw_text, encoding="utf-8")

    added = [k for k in new if k not in old]
    removed = [k for k in old if k not in new]
    changed = [k for k in new if k in old and new[k] != old[k]]
    missing = [k for k in new if k not in translated]

    PENDING.write_text(
        json.dumps(
            OrderedDict(
                (
                    key,
                    {
                        "part": key_to_part[key],
                        "en": new[key],
                        "old_en": old.get(key),
                    },
                )
                for key in missing
            ),
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    CHANGED.write_text(
        json.dumps(
            OrderedDict(
                (
                    key,
                    {
                        "part": key_to_part[key],
                        "old_en": old[key],
                        "new_en": new[key],
                        "ru": translated.get(key),
                    },
                )
                for key in changed
            ),
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    print(f"source: {len(new)} keys, {len(parts)} parts ({args.size} per part)")
    print(f"translated carried over: {len(new) - len(missing)}")
    print(f"added: {len(added)}")
    print(f"removed: {len(removed)}")
    print(f"changed English: {len(changed)}")
    print(f"still untranslated: {len(missing)} (see work/pending.json)")
    print(f"review changed: {len(changed)} (see work/changed.json)")
    if removed:
        print("  removed:", removed[:10])


if __name__ == "__main__":
    main()
