#!/usr/bin/env python3
"""Review lang/ru.json for terminology drift and suspicious strings.

Usage:
    python3 tools/review.py [--limit 200]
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

# Terms that must not appear as variants in the Russian UI.
FORBIDDEN = {
    "Судья": "Judge должен быть «Арбитр»",
    "Ведущий": "Judge должен быть «Арбитр»",
    "Мастер игры": "Judge должен быть «Арбитр»",
    "Хиты": "Hit Points должны быть «Очки Здоровья»",
    "ХП": "Hit Points должны быть «Очки Здоровья»",
    "Класс Защиты": "Armor Class должен быть «Класс брони»",
    "Профессионализм": "Proficiencies должны быть «Навыки»",
    "Профа": "Proficiencies должны быть «Навыки»",
    "Кубик здоровья": "Hit Dice должны быть «Кости Здоровья»",
    "Опыт очков": "Experience должен быть «Опыт»",
}

# Latin words that are fine in a Russian UI.
ALLOW_LATIN = {
    "ACKS",
    "Foundry",
    "VTT",
    "UUID",
    "GM",
    "NPC",
    "PC",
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
    "PDF",
    "HTML",
    "JSON",
    "API",
    "URL",
    "ID",
    "AI",
    "d",
    "vs",
    "and",
    "or",
    "the",
    "of",
    "in",
    "to",
    "on",
    "from",
    "with",
    "for",
    "by",
    "per",
}

LATIN_WORD = re.compile(r"\b[A-Za-z][A-Za-z'’-]{2,}\b")
CYRILLIC = re.compile(r"[А-Яа-яЁё]")
PLACEHOLDER = re.compile(r"\{[^{}]+\}")


def flatten(value, prefix=""):
    if isinstance(value, dict):
        for key, item in value.items():
            yield from flatten(item, f"{prefix}.{key}" if prefix else key)
    else:
        yield prefix, value


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=200)
    args = parser.parse_args()

    raw = json.loads(SOURCE.read_text(encoding="utf-8"), object_pairs_hook=OrderedDict)
    source = OrderedDict((k, str(v)) for k, v in flatten(raw))
    target = json.loads(TARGET.read_text(encoding="utf-8"), object_pairs_hook=OrderedDict)

    findings: list[tuple[str, str]] = []

    for key in source:
        text = target.get(key)
        if not isinstance(text, str):
            continue
        for bad, why in FORBIDDEN.items():
            if bad.lower() in text.lower():
                findings.append((key, f"{why}: {bad!r}"))
        # Placeholder multiplicity must be preserved exactly; order may change
        # with Russian word order.
        if sorted(PLACEHOLDER.findall(str(source[key]))) != sorted(PLACEHOLDER.findall(text)):
            findings.append((key, "placeholder number differs"))
        # Latin words that are not allow-listed and not inside a placeholder,
        # HTML tag, code span or URL.
        stripped = PLACEHOLDER.sub(" ", text)
        stripped = re.sub(r"<[^>]+>", " ", stripped)
        stripped = re.sub(r"@[A-Za-z]+\[[^\]]*\]", " ", stripped)
        stripped = re.sub(r"https?://\S+", " ", stripped)
        stripped = re.sub(r"`[^`]*`", " ", stripped)
        words = [w for w in LATIN_WORD.findall(stripped) if w not in ALLOW_LATIN]
        if CYRILLIC.search(stripped) and words:
            # Report only sentences with several Latin words; a single foreign
            # name or abbreviation is expected.
            if len(words) >= 3:
                findings.append((key, "latin words: " + ", ".join(sorted(set(words))[:8])))

    print(f"findings: {len(findings)}")
    for key, why in findings[: args.limit]:
        print(f"  {key}\n    {why}\n    ru: {target.get(key, '')[:160]}")


if __name__ == "__main__":
    main()
