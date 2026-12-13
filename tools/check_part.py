#!/usr/bin/env python3
"""Check one translated part against its English source.

Usage:
    python3 tools/check_part.py ACKS-LIB.01.json
    python3 tools/check_part.py --all
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "work" / "source"
DST = ROOT / "work" / "translated"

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


def flatten(value, prefix=""):
    if isinstance(value, dict):
        for key, item in value.items():
            yield from flatten(item, f"{prefix}.{key}" if prefix else key)
    else:
        yield prefix, value


def check_part(part: str, verbose: bool = True) -> list[str]:
    src_path = SRC / part
    dst_path = DST / part
    problems: list[str] = []
    if not dst_path.exists():
        return [f"{part}: missing translated file"]

    try:
        src = json.loads(src_path.read_text(encoding="utf-8"))
        dst = json.loads(dst_path.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        return [f"{part}: invalid JSON: {exc}"]

    src_flat = dict(flatten(src))
    dst_flat = dict(flatten(dst))

    missing = [k for k in src_flat if k not in dst_flat]
    extra = [k for k in dst_flat if k not in src_flat]
    if missing:
        problems.append(f"{part}: missing {len(missing)} keys: {missing[:8]}")
    if extra:
        problems.append(f"{part}: extra {len(extra)} keys: {extra[:8]}")

    for key in src_flat:
        if key not in dst_flat:
            continue
        source = str(src_flat[key])
        target = dst_flat[key]
        if not isinstance(target, str):
            problems.append(f"{part}: {key}: value is not a string")
            continue
        if not target.strip():
            problems.append(f"{part}: {key}: empty translation")
            continue
        if placeholder_counts(source) != placeholder_counts(target):
            problems.append(
                f"{part}: {key}: placeholders differ: "
                f"{placeholder_counts(source)} != "
                f"{placeholder_counts(target)}"
            )
        if sorted(HTML_TAG.findall(source)) != sorted(HTML_TAG.findall(target)):
            problems.append(f"{part}: {key}: HTML tags differ")
        # Flag CJK characters the translator introduced.  Source strings may
        # legitimately contain fullwidth punctuation (＋, －), so ignore any
        # character that is already present in the English string.
        cjk_target = {ch for ch in target if CJK.match(ch)}
        cjk_source = {ch for ch in source if CJK.match(ch)}
        if cjk_target - cjk_source:
            problems.append(
                f"{part}: {key}: CJK characters in translation: "
                f"{''.join(sorted(cjk_target - cjk_source))}"
            )
        # Flag a fully untranslated sentence, but allow proper nouns, dice, code.
        # Ignore placeholders and tags: "{label} {value}" has nothing to translate.
        target_words = LATIN_WORD.findall(PLACEHOLDER.sub(" ", HTML_TAG.sub(" ", target)))
        if (
            CYRILLIC.search(source) is None
            and CYRILLIC.search(target) is None
            and len(target_words) >= 2
            and target.strip() == source.strip()
        ):
            problems.append(f"{part}: {key}: looks untranslated")
    if verbose and not problems:
        print(f"{part}: OK ({len(src_flat)} keys)")
    return problems


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("part", nargs="?")
    parser.add_argument("--all", action="store_true")
    args = parser.parse_args()

    if args.all:
        parts = sorted(p.name for p in SRC.glob("*.json"))
    elif args.part:
        parts = [args.part]
    else:
        parser.error("give a part name or --all")

    all_problems: list[str] = []
    for part in parts:
        all_problems.extend(check_part(part, verbose=not args.all))
    if all_problems:
        print(f"\n{len(all_problems)} problem(s):")
        for problem in all_problems:
            print("  -", problem)
        sys.exit(1)
    print(f"\nAll {len(parts)} part(s) OK")


if __name__ == "__main__":
    main()
