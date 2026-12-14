#!/usr/bin/env python3
"""Split the original en.json into translatable parts.

The original language file is mostly a flat object of dotted keys (for example
``ACKS-LIB.sheet.title``) plus one nested ``TYPES`` object.  We split it by the
first dotted segment so that a translator can work on one feature at a time.

Usage:
    python3 tools/split.py [--size 250]
"""
from __future__ import annotations

import argparse
import json
from collections import OrderedDict
from pathlib import Path

from upstream import module_dir

ROOT = Path(__file__).resolve().parents[1]
SOURCE = module_dir() / "lang" / "en.json"
OUT = ROOT / "work" / "source"
MANIFEST = ROOT / "work" / "manifest.json"


def flatten(value, prefix=""):
    """Yield dotted key/value leaves from the hybrid nested/flat source file."""
    if isinstance(value, dict):
        for key, item in value.items():
            yield from flatten(item, f"{prefix}.{key}" if prefix else key)
    else:
        yield prefix, value


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--size", type=int, default=250, help="entries per part")
    args = parser.parse_args()

    raw = json.loads(SOURCE.read_text(encoding="utf-8"), object_pairs_hook=OrderedDict)
    data: OrderedDict[str, object] = OrderedDict()
    for key, value in flatten(raw):
        data[key] = value

    groups: dict[str, OrderedDict[str, object]] = OrderedDict()
    for key, value in data.items():
        namespace = key.split(".", 1)[0]
        groups.setdefault(namespace, OrderedDict())[key] = value

    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.glob("*.json"):
        old.unlink()

    manifest = []
    for namespace, entries in groups.items():
        items = list(entries.items())
        chunks = [items[i : i + args.size] for i in range(0, len(items), args.size)]
        for index, chunk in enumerate(chunks, start=1):
            part = f"{namespace}.{index:02d}.json"
            payload = OrderedDict(chunk)
            (OUT / part).write_text(
                json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
            )
            chars = sum(len(str(v)) for _, v in chunk)
            manifest.append(
                {
                    "part": part,
                    "namespace": namespace,
                    "index": index,
                    "parts": len(chunks),
                    "keys": len(chunk),
                    "chars": chars,
                    "first": chunk[0][0],
                    "last": chunk[-1][0],
                }
            )

    MANIFEST.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    total_keys = sum(m["keys"] for m in manifest)
    total_chars = sum(m["chars"] for m in manifest)
    print(f"Wrote {len(manifest)} parts, {total_keys} keys, {total_chars} chars")
    for m in manifest:
        print(f"  {m['part']:<34} {m['keys']:>4} keys {m['chars']:>7} chars")


if __name__ == "__main__":
    main()
