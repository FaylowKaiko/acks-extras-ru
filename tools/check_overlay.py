#!/usr/bin/env python3
"""Check the ACKS system-key overlay against the installed system language file.

The module prints a small number of `ACKS.*` keys directly.  We translate only
those keys, not the whole system.  This script verifies that every overlay key
exists in the installed system and keeps the same placeholders and HTML tags.

Usage:
    python3 tools/check_overlay.py [path/to/system/en.json]
"""
from __future__ import annotations

import json
import re
import sys
from collections import OrderedDict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OVERLAY = ROOT / "work" / "system-overlay-ru.json"
DEFAULT_SYSTEM = Path.home() / ".local/share/FoundryVTT/Data/systems/acks/lang/en.json"

PLACEHOLDER = re.compile(r"\{[^{}]+\}")
HTML_TAG = re.compile(r"<[^>]+>")


def flatten(value, prefix=""):
    if isinstance(value, dict):
        for key, item in value.items():
            yield from flatten(item, f"{prefix}.{key}" if prefix else key)
    else:
        yield prefix, value


def counts(text: str, pattern: re.Pattern) -> dict[str, int]:
    out: dict[str, int] = {}
    for token in pattern.findall(text):
        out[token] = out.get(token, 0) + 1
    return out


def main() -> None:
    system_path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_SYSTEM
    system = dict(flatten(json.loads(system_path.read_text(encoding="utf-8"))))
    overlay = json.loads(OVERLAY.read_text(encoding="utf-8"), object_pairs_hook=OrderedDict)

    missing = [k for k in overlay if k not in system]
    bad_placeholders = []
    bad_tags = []
    for key, text in overlay.items():
        if key not in system:
            continue
        source = str(system[key])
        if counts(source, PLACEHOLDER) != counts(text, PLACEHOLDER):
            bad_placeholders.append(key)
        if sorted(HTML_TAG.findall(source)) != sorted(HTML_TAG.findall(text)):
            bad_tags.append(key)

    print(f"overlay keys: {len(overlay)}")
    print(f"missing in system: {len(missing)}")
    for key in missing:
        print("  -", key)
    print(f"placeholder mismatches: {len(bad_placeholders)}")
    for key in bad_placeholders:
        print("  !", key)
    print(f"HTML mismatches: {len(bad_tags)}")
    for key in bad_tags:
        print("  !", key)

    if missing or bad_placeholders or bad_tags:
        sys.exit(1)
    print("OK")


if __name__ == "__main__":
    main()
