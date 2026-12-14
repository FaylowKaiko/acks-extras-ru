#!/usr/bin/env python3
"""Validate lang/ru.json against the original lang/en.json.

Usage:
    python3 tools/validate.py [--strict]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import OrderedDict
from pathlib import Path

from upstream import module_dir

ROOT = Path(__file__).resolve().parents[1]
SOURCE = module_dir() / "lang" / "en.json"
TARGET = ROOT / "lang" / "ru.json"

PLACEHOLDER = re.compile(r"\{[^{}]+\}")
HTML_TAG = re.compile(r"<[^>]+>")
CJK = re.compile(r"[\u3000-\u9fff\uff00-\uffef]")
CYRILLIC = re.compile(r"[А-Яа-яЁё]")
LATIN_WORD = re.compile(r"[A-Za-z]{4,}")


def placeholder_counts(text: str) -> dict[str, int]:
    counts: dict[str, int] = {}
    for token in PLACEHOLDER.findall(text):
        counts[token] = counts.get(token, 0) + 1
    return counts

# Strings that are allowed to stay identical to English.
ALLOW_SAME = {
    "OK",
    "AC",
    "HD",
    "HP",
    "XP",
    "GP",
    "SP",
    "CP",
    "RR",
    "JJ",
    "TT",
    "MM",
    "PC",
    "NPC",
    "GM",
    "UUID",
    "Foundry VTT",
    "ACKS",
    "ACKS II",
}


def flatten(value, prefix=""):
    if isinstance(value, dict):
        for key, item in value.items():
            yield from flatten(item, f"{prefix}.{key}" if prefix else key)
    else:
        yield prefix, value


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--strict", action="store_true")
    args = parser.parse_args()

    raw = json.loads(SOURCE.read_text(encoding="utf-8"), object_pairs_hook=OrderedDict)
    source = OrderedDict(flatten(raw))
    target_raw = json.loads(TARGET.read_text(encoding="utf-8"), object_pairs_hook=OrderedDict)
    target = OrderedDict(flatten(target_raw))

    problems: list[str] = []
    warnings: list[str] = []

    missing = [k for k in source if k not in target]
    extra = [k for k in target if k not in source]
    if missing:
        problems.append(f"missing {len(missing)} keys: {missing[:12]}")
    if extra:
        warnings.append(f"extra {len(extra)} keys: {extra[:12]}")

    for key, source_value in source.items():
        if key not in target:
            continue
        source_text = str(source_value)
        target_text = target[key]
        if not isinstance(target_text, str):
            problems.append(f"{key}: not a string")
            continue
        if not target_text.strip():
            problems.append(f"{key}: empty")
            continue
        if placeholder_counts(source_text) != placeholder_counts(target_text):
            problems.append(
                f"{key}: placeholders {placeholder_counts(source_text)} "
                f"!= {placeholder_counts(target_text)}"
            )
        if sorted(HTML_TAG.findall(source_text)) != sorted(HTML_TAG.findall(target_text)):
            problems.append(f"{key}: HTML tags differ")
        cjk_target = {ch for ch in target_text if CJK.match(ch)}
        cjk_source = {ch for ch in source_text if CJK.match(ch)}
        if cjk_target - cjk_source:
            problems.append(f"{key}: CJK characters")
        if source_text == target_text and source_text.strip() not in ALLOW_SAME:
            target_words = LATIN_WORD.findall(
                PLACEHOLDER.sub(" ", HTML_TAG.sub(" ", target_text))
            )
            if CYRILLIC.search(target_text) is None and len(target_words) >= 2:
                warnings.append(f"{key}: identical to English: {source_text[:80]!r}")
        if len(target_text) > max(80, len(source_text) * 2.2):
            warnings.append(
                f"{key}: much longer than source ({len(source_text)} -> {len(target_text)})"
            )

    print(f"source keys: {len(source)}")
    print(f"target keys: {len(target)}")
    print(f"coverage: {len(target) / len(source):.1%}")
    print(f"problems: {len(problems)}")
    print(f"warnings: {len(warnings)}")
    for item in problems[:200]:
        print("  PROBLEM:", item)
    for item in warnings[:100]:
        print("  WARN:", item)

    if problems or (args.strict and warnings):
        sys.exit(1)


if __name__ == "__main__":
    main()
