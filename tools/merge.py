#!/usr/bin/env python3
"""Merge translated parts into lang/ru.json.

Reads every work/translated/*.json, flattens it, and writes a single flat
language file in the original key order. Missing keys are simply omitted so
Foundry's English fallback keeps working.

Usage:
    python3 tools/merge.py
"""
from __future__ import annotations

import json
import re
from collections import OrderedDict
from pathlib import Path

from upstream import module_dir

ROOT = Path(__file__).resolve().parents[1]
SOURCE = module_dir() / "lang" / "en.json"
PARTS = ROOT / "work" / "translated"
LITERALS = ROOT / "work" / "literal-labels.json"
SYSTEM_OVERLAY = ROOT / "work" / "system-overlay-ru.json"
OUT = ROOT / "lang" / "ru.json"

# Keep book citations consistent across translator runs: translators are told
# to leave `RR p.267` alone but to render chapters as «гл.».
CITATION = re.compile(r"\b(RR|JJ|MM|TT)\s+(?:ch\.|Chapter)\s*")


def normalize_citations(text: str) -> str:
    return CITATION.sub(r"\1 гл. ", text)


def flatten(value, prefix=""):
    if isinstance(value, dict):
        for key, item in value.items():
            yield from flatten(item, f"{prefix}.{key}" if prefix else key)
    else:
        yield prefix, value


def main() -> None:
    raw = json.loads(SOURCE.read_text(encoding="utf-8"), object_pairs_hook=OrderedDict)
    source = OrderedDict(flatten(raw))

    translated: dict[str, str] = {}
    for path in sorted(PARTS.glob("*.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except Exception as exc:  # noqa: BLE001
            print(f"skip {path.name}: invalid JSON: {exc}")
            continue
        for key, value in flatten(data):
            if isinstance(value, str):
                translated[key] = value

    out: OrderedDict[str, str] = OrderedDict()
    for key, source_value in source.items():
        if key not in translated:
            continue
        # Strings made only of placeholders, tags, punctuation, digits or
        # symbols have nothing to translate; keep them byte-for-byte.
        cleaned = re.sub(
            r"\{[^{}]+\}|<[^>]+>|@\w+\[[^\]]*\]|https?://\S+",
            "",
            str(source_value),
        )
        if not re.search(r"[A-Za-zА-Яа-яЁё]", cleaned):
            out[key] = str(source_value)
        else:
            out[key] = normalize_citations(translated[key])

    # Hard-coded enum labels are translated by using the English string itself
    # as a key.  They are written last so they can also override a source entry.
    literal_count = 0
    if LITERALS.exists():
        literals = json.loads(LITERALS.read_text(encoding="utf-8"), object_pairs_hook=OrderedDict)
        for key, value in literals.items():
            if not isinstance(key, str) or not isinstance(value, str):
                continue
            if key in source:
                out[key] = value
            elif key not in out:
                out[key] = value
                literal_count += 1

    # A small set of ACKS system keys the module prints directly.  The module's
    # own language file cannot translate them, so the overlay supplies them.
    system_count = 0
    if SYSTEM_OVERLAY.exists():
        overlay = json.loads(
            SYSTEM_OVERLAY.read_text(encoding="utf-8"), object_pairs_hook=OrderedDict
        )
        for key, value in overlay.items():
            if not isinstance(key, str) or not isinstance(value, str):
                continue
            if key not in source:
                out[key] = normalize_citations(value)
                system_count += 1

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(
        json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    missing = [k for k in source if k not in out]
    extra = [k for k in translated if k not in source]
    print(f"source: {len(source)} keys")
    print(f"translated: {len(out)} keys ({len(out) / len(source):.1%})")
    print(f"literals: {literal_count} extra keys")
    print(f"system overlay: {system_count} extra keys")
    print(f"missing: {len(missing)}")
    print(f"extra: {len(extra)}")
    if missing:
        print("first missing:", missing[:10])
    if extra:
        print("first extra:", extra[:10])


if __name__ == "__main__":
    main()
