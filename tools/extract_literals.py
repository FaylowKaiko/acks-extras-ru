#!/usr/bin/env python3
"""Extract hard-coded UI labels from the original module's JS.

The original module keeps some enum labels as plain English strings (for
example ``label: "Animal"``).  They are rendered through Foundry's localize
helpers, so we can translate them by adding the English string itself as a key
in ru.json.  This script lists candidates for review.

Usage:
    python3 tools/extract_literals.py
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from upstream import module_dir

ROOT = Path(__file__).resolve().parents[1]
SOURCE = module_dir()
OUT = ROOT / "work" / "literal-candidates.json"

# label: "Animal" / title: "..." / text: "..." / name: "..." / placeholder: "..."
PATTERN = re.compile(
    r"\b(?:label|title|text|name|placeholder|tooltip|message|description)\s*:\s*([\"'])(.*?)\1",
    re.S,
)
COMMENTS = re.compile(r"/\*.*?\*/|//[^\n]*", re.S)

SKIP = re.compile(
    r"^(?:"
    r"ACKS[-.]|TYPES\.|@|https?://|systems/|modules/|icons/|assets/|"
    r"[a-z0-9_.-]+/[a-z0-9_./-]*|"
    r"[A-Z][A-Z0-9_]*$|"
    r"[a-z][A-Za-z0-9_]*$|"
    r"[A-Za-z0-9_]+(?:\.[A-Za-z0-9_]+)+$|"
    r"[\d\s.,;:%+\-–—/\\|()\[\]{}<>#*]+$"
    r")"
)
CODE_HINT = re.compile(
    r"(?:"
    r"^\s*[{}\[\]()]|=>|\bfunction\b|\breturn\b|\bconst\b|\blet\b|"
    r"\btrue\b|\bfalse\b|\bnull\b|\bundefined\b|"
    r"\$\{|</?[a-z]|\\n|\\t"
    r")"
)

# Plain label maps whose values reach a select through `choicesOf` (Foundry
# localises option labels), so their strings are keys too even though they are
# not written as `label: "..."`.  These are the fighting styles in
# `scripts/lib/vocab.mjs`.
EXTRA_LABELS = {
    "Single Weapon",
    "Dual Weapon",
    "Two-Handed Weapon",
    "Weapon & Shield",
    "Missile",
}

# Diagnostic labels: `label`/`name` fields that only key the importer's work or
# word its console messages.  They never reach a sheet, so translating them
# would add language keys Foundry never looks up.
INTERNAL_LABELS = {
    "keyed places",
    "magic items",
    "no label directly inside brackets",
    "points of interest",
    "the world",
}


def main() -> None:
    found: dict[str, dict] = {}
    for path in sorted((SOURCE / "scripts").rglob("*.mjs")):
        text = COMMENTS.sub("", path.read_text(encoding="utf-8"))
        for match in PATTERN.finditer(text):
            value = match.group(2).strip()
            if not value or len(value) < 2 or len(value) > 160:
                continue
            if SKIP.search(value) or CODE_HINT.search(value):
                continue
            if not re.search(r"[A-Za-z]{2,}", value):
                continue
            rel = str(path.relative_to(SOURCE))
            found.setdefault(value, {"value": value, "files": [], "count": 0})
            found[value]["count"] += 1
            if rel not in found[value]["files"]:
                found[value]["files"].append(rel)

    for value in EXTRA_LABELS:
        found.setdefault(value, {"value": value, "files": ["scripts/lib/vocab.mjs"], "count": 1})

    for value in INTERNAL_LABELS:
        found.pop(value, None)

    rows = sorted(found.values(), key=lambda r: (-r["count"], r["value"]))
    OUT.write_text(
        json.dumps(rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"Wrote {len(rows)} candidates to {OUT}")
    for row in rows[:80]:
        print(f"{row['count']:>2}  {row['value']}")


if __name__ == "__main__":
    main()
