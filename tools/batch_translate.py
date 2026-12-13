#!/usr/bin/env python3
"""Translate source parts through the local `opencode run` CLI.

The script is a fallback for environments where subagents are unavailable.  It
runs several free models in parallel, one source part per process, validates the
result, and retries failed parts with another model.

Usage:
    python3 tools/batch_translate.py --workers 6
    python3 tools/batch_translate.py --workers 6 --only ACKS-ABILITIES.01.json
"""
from __future__ import annotations

import argparse
import json
import os
import re
import signal
import subprocess
import sys
import threading
import time
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "work" / "source"
TRANSLATED = ROOT / "work" / "translated"
LOGS = ROOT / "work" / "logs"
REPORT = ROOT / "work" / "batch_report.json"
CHECK = ROOT / "tools" / "check_part.py"

MODELS = [
    "opencode/flint-v1.1-free",
    "opencode/hy4-flash-free",
    "opencode/iceman-free",
    "opencode/seaglass-alpha-free",
    "opencode/big-pickle",
    "opencode/mimo-v2.6-flash-free",
]

PLACEHOLDER = re.compile(r"\{[^{}]+\}")
HTML_TAG = re.compile(r"<[^>]+>")
USAGE_LIMIT = re.compile(r"usage limit|usage_limit|quota|rate limit", re.I)
UNAVAILABLE = re.compile(
    r"not available in your country|model is unavailable|upstream request failed", re.I
)

PROMPT = """Ты профессиональный переводчик интерфейса Foundry VTT на русский язык.
Рабочая папка: {root}

Прочитай только два файла: work/TRANSLATION_GUIDE.md и work/glossary.tsv.
Не исследуй другие файлы и не ищи примеры.

Переведи ВСЕ ключи из work/source/{part} на русский. Запиши результат в
work/translated/{part} как валидный JSON-объект с теми же ключами и порядком.
Значения — только русский текст. Сохраняй {{подстановки}}, HTML-теги, числа,
формулы, коды, названия книг и ссылки вроде RR p.267 без изменений. Не добавляй
и не удаляй ключи. Не используй Markdown-обёртки.

После записи файла запусти: python3 tools/check_part.py {part}
Если есть замечания — исправь их. В конце ответа кратко сообщи число ключей и
результат проверки.
"""


def flatten(value, prefix=""):
    if isinstance(value, dict):
        for key, item in value.items():
            yield from flatten(item, f"{prefix}.{key}" if prefix else key)
    else:
        yield prefix, value


def read_flat(path: Path) -> OrderedDict[str, str]:
    raw = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=OrderedDict)
    return OrderedDict((k, str(v)) for k, v in flatten(raw))


def placeholder_counts(text: str) -> dict[str, int]:
    counts: dict[str, int] = {}
    for token in PLACEHOLDER.findall(text):
        counts[token] = counts.get(token, 0) + 1
    return counts


def validate(part: str) -> tuple[bool, str]:
    source_path = SOURCE / part
    target_path = TRANSLATED / part
    if not target_path.exists():
        return False, "missing output"
    try:
        source = read_flat(source_path)
        target = read_flat(target_path)
    except Exception as exc:  # noqa: BLE001
        return False, f"invalid JSON: {exc}"

    missing = [k for k in source if k not in target]
    extra = [k for k in target if k not in source]
    if missing or extra:
        return False, f"keys differ: missing={len(missing)} extra={len(extra)}"

    for key, source_text in source.items():
        text = target[key]
        if not isinstance(text, str) or not text.strip():
            return False, f"{key}: empty"
        if placeholder_counts(source_text) != placeholder_counts(text):
            return False, f"{key}: placeholders differ"
        if sorted(HTML_TAG.findall(source_text)) != sorted(HTML_TAG.findall(text)):
            return False, f"{key}: HTML tags differ"
    return True, "ok"


def pending_parts(only: list[str] | None = None) -> list[str]:
    parts = sorted(p.name for p in SOURCE.glob("*.json"))
    if only:
        wanted = set(only)
        parts = [p for p in parts if p in wanted]
    result = []
    for part in parts:
        ok, _ = validate(part)
        if not ok:
            result.append(part)
    return result


class State:
    def __init__(self, parts: list[str], workers: int):
        self.lock = threading.Lock()
        self.queue = [(part, 0) for part in parts]
        self.active: dict[str, str] = {}
        self.done: list[str] = []
        self.failed: list[dict] = []
        self.exhausted: set[str] = set()
        self.workers = workers
        self.finished = False

    def next(self) -> tuple[str, int] | None:
        with self.lock:
            if not self.queue:
                return None
            return self.queue.pop(0)

    def requeue(self, part: str, attempt: int) -> None:
        with self.lock:
            if attempt < 3:
                self.queue.append((part, attempt))

    def mark_done(self, part: str) -> None:
        with self.lock:
            self.done.append(part)

    def mark_failed(self, part: str, reason: str) -> None:
        with self.lock:
            self.failed.append({"part": part, "reason": reason})

    def exhaust(self, model: str) -> None:
        with self.lock:
            self.exhausted.add(model)
            print(f"!! model exhausted: {model}", flush=True)

    def available(self, index: int) -> str | None:
        with self.lock:
            models = [m for m in MODELS if m not in self.exhausted]
        if not models:
            return None
        return models[index % len(models)]


def run_job(part: str, model: str, attempt: int) -> tuple[bool, str, str]:
    LOGS.mkdir(parents=True, exist_ok=True)
    log_path = LOGS / f"{part}.{attempt}.log"
    prompt = PROMPT.format(root=ROOT, part=part)
    target = TRANSLATED / part
    if target.exists():
        target.unlink()
    print(f"-> {part} [{model}] attempt {attempt + 1}", flush=True)
    with log_path.open("w", encoding="utf-8") as log:
        proc = subprocess.Popen(
            [
                "opencode",
                "run",
                "--model",
                model,
                "--auto",
                prompt,
            ],
            cwd=ROOT,
            stdout=log,
            stderr=subprocess.STDOUT,
            text=True,
            start_new_session=True,
        )
        try:
            proc.wait(timeout=720)
        except subprocess.TimeoutExpired:
            try:
                os.killpg(proc.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
            try:
                proc.wait(timeout=15)
            except subprocess.TimeoutExpired:
                try:
                    os.killpg(proc.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
            return False, "timeout", str(log_path)

    output = log_path.read_text(encoding="utf-8", errors="replace")
    if USAGE_LIMIT.search(output):
        return False, "usage limit", str(log_path)
    if UNAVAILABLE.search(output):
        return False, "model unavailable", str(log_path)
    ok, reason = validate(part)
    if ok:
        return True, "ok", str(log_path)
    if not output.strip():
        return False, "empty output", str(log_path)
    return False, reason, str(log_path)


def worker(state: State, index: int) -> None:
    while True:
        item = state.next()
        if item is None:
            return
        part, attempt = item
        # Another batch may have finished this part while it sat in the queue.
        ok, _ = validate(part)
        if ok:
            state.mark_done(part)
            continue
        model = state.available(index)
        if model is None:
            state.requeue(part, attempt)
            return
        try:
            ok, reason, log_path = run_job(part, model, attempt)
        except Exception as exc:  # noqa: BLE001
            ok, reason, log_path = False, f"crashed: {exc}", ""
        if ok:
            state.mark_done(part)
            print(f"OK {part} [{model}] ({log_path})", flush=True)
        else:
            print(f"FAIL {part} [{model}]: {reason} ({log_path})", flush=True)
            if reason in {"usage limit", "model unavailable", "empty output"}:
                state.exhaust(model)
            state.requeue(part, attempt + 1)
            if attempt + 1 >= 3:
                state.mark_failed(part, reason)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--models", nargs="*", help="override the model list")
    parser.add_argument("--only", nargs="*")
    args = parser.parse_args()

    if args.models:
        MODELS[:] = args.models

    parts = pending_parts(args.only)
    print(f"pending parts: {len(parts)}", flush=True)
    if not parts:
        return

    state = State(parts, args.workers)
    started = time.time()
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = [pool.submit(worker, state, i) for i in range(args.workers)]
        for future in futures:
            future.result()

    report = {
        "elapsed_seconds": round(time.time() - started, 1),
        "done": sorted(state.done),
        "failed": state.failed,
        "exhausted_models": sorted(state.exhausted),
    }
    REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
