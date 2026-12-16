#!/usr/bin/env python3
"""Заменяет print(...) на вызовы логгера (FDA_logging.get_logger).

Уровень выбирается по тегу в начале сообщения:
    [КРИТИЧЕСКАЯ ОШИБКА] -> critical      [ОШИБКА] -> error
    [ВНИМАНИЕ], [СТОП], [Пропуск], [сеть], [JSON], [Кэш], [429], [HTTP ..],
    [Open-Meteo], [METAR] и любые теги с кодом ответа -> warning
    всё остальное -> info

Текст сообщений не меняется. Вызовы print с аргументами end=, sep=, file=, flush=
не трогаются и выводятся в отчёте. Замена выполняется по AST, переводы строк
(CRLF/LF) сохраняются.

Использование:
    python scripts/tools/prints_to_logging.py python/FDA_main_analyzer.py --logger fda.analyzer
    python scripts/tools/prints_to_logging.py python/FDA_main_analyzer.py --dry-run
"""
import argparse
import ast
import re
import sys
from collections import Counter
from pathlib import Path

WARN_PREFIXES = ("ВНИМАНИЕ", "СТОП", "Пропуск", "сеть", "JSON", "Кэш", "Open-Meteo", "METAR", "429", "HTTP")
TAG_RE = re.compile(r"^\s*\[([^\]]+)\]")


def leading_text(node):
    """Начало текста первого аргумента print (то, что видно в самом начале строки)."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.JoinedStr):
        text = ""
        for part in node.values:
            if isinstance(part, ast.Constant) and isinstance(part.value, str):
                text += part.value
            else:
                text += "{}"
        return text
    if isinstance(node, ast.BinOp):
        return leading_text(node.left)
    return ""


def level_for(text):
    match = TAG_RE.match(text)
    if not match:
        return "info"
    tag = match.group(1)
    if tag.startswith("КРИТИЧЕСКАЯ"):
        return "critical"
    if "ОШИБКА" in tag:
        return "error"
    if tag.startswith(WARN_PREFIXES) or "{" in tag:
        return "warning"
    return "info"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("file")
    parser.add_argument("--logger", default=None, help="имя логгера, по умолчанию fda.<имя файла>")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    path = Path(args.file)
    raw = path.read_bytes().decode("utf-8")
    newline = "\r\n" if "\r\n" in raw else "\n"
    tree = ast.parse(raw)
    lines = raw.split(newline)

    edits, skipped = [], []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "print":
            if node.keywords:
                skipped.append(node.lineno)
                continue
            text = leading_text(node.args[0]) if node.args else ""
            edits.append((node.lineno, node.col_offset, level_for(text)))

    counts = Counter(level for _, _, level in edits)
    for lineno, col, level in sorted(edits, reverse=True):
        encoded = lines[lineno - 1].encode("utf-8")
        assert encoded[col:col + 5] == b"print", f"строка {lineno}: ожидался print"
        lines[lineno - 1] = (encoded[:col] + f"log.{level}".encode() + encoded[col + 5:]).decode("utf-8")

    if edits and "get_logger" not in raw:
        last_import = max(
            (n.end_lineno for n in tree.body if isinstance(n, (ast.Import, ast.ImportFrom))), default=0)
        name = args.logger or f"fda.{path.stem.replace('FDA_', '').lower()}"
        lines[last_import:last_import] = ["from FDA_logging import get_logger", "", f'log = get_logger("{name}")']

    print(f"{path}: заменено print -> log: {len(edits)} {dict(counts)}")
    if skipped:
        print(f"  не тронуты (есть end=/file=/flush=...): строки {skipped}")
    if not args.dry_run and edits:
        path.write_bytes(newline.join(lines).encode("utf-8"))
        print("  файл обновлён")
    return 0


if __name__ == "__main__":
    sys.exit(main())
