#!/usr/bin/env python3
"""Run every local check in order.

Usage:
    python3 tools/check_all.py [--build]
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

STEPS = [
    ("merge", [sys.executable, "tools/merge.py"]),
    ("expand", [sys.executable, "tools/test_expand.py"]),
    ("validate", [sys.executable, "tools/validate.py"]),
    ("literals", [sys.executable, "tools/check_literals.py"]),
    ("overlay", [sys.executable, "tools/check_overlay.py"]),
    ("review", [sys.executable, "tools/review.py", "--limit", "50"]),
]


def main() -> None:
    for name, command in STEPS:
        print(f"\n== {name} ==", flush=True)
        result = subprocess.run(command, cwd=ROOT)
        if result.returncode not in (0, 1):
            raise SystemExit(result.returncode)
        if result.returncode == 1 and name not in {"validate", "review"}:
            raise SystemExit(f"{name} failed")
    if "--build" in sys.argv:
        print("\n== build ==", flush=True)
        subprocess.run([sys.executable, "tools/build_zip.py"], cwd=ROOT, check=True)


if __name__ == "__main__":
    main()
