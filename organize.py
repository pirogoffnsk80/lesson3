#!/usr/bin/env python3
"""Раскладка копий полевых материалов «Тихие протоки».

Обрабатывает обычные файлы верхнего уровня input/, копирует их по
согласованным маршрутам в output/ и перезаписывает отчёт report.md.
Использует только стандартную библиотеку Python 3.14.
"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent
INPUT_DIR = PROJECT_ROOT / "input"
OUTPUT_DIR = PROJECT_ROOT / "output"
REPORT_PATH = PROJECT_ROOT / "report.md"

STATUS_COPIED = "скопирован"
STATUS_SKIPPED = "пропущен"
STATUS_CONFLICT = "конфликт"


def destination_dir(source: Path) -> Path:
    """Выбирает папку назначения по имени и расширению файла."""
    if source.name == "field-guide.md":
        return OUTPUT_DIR / "guides"
    suffix = source.suffix.lower()
    if suffix == ".txt":
        return OUTPUT_DIR / "notes"
    if suffix in {".jpg", ".jpeg"}:
        return OUTPUT_DIR / "photos"
    return OUTPUT_DIR / "review"


def same_content(left: Path, right: Path) -> bool:
    """Сравнивает содержимое двух файлов побайтово."""
    if left.stat().st_size != right.stat().st_size:
        return False
    with left.open("rb") as f_left, right.open("rb") as f_right:
        while True:
            block_left = f_left.read(65536)
            block_right = f_right.read(65536)
            if block_left != block_right:
                return False
            if not block_left:
                return True


def process(source: Path) -> tuple[str, str, str]:
    """Копирует один файл и возвращает (путь назначения, статус, причину)."""
    dest_dir = destination_dir(source)
    dest = dest_dir / source.name
    rel_source = source.relative_to(PROJECT_ROOT).as_posix()
    rel_dest = dest.relative_to(PROJECT_ROOT).as_posix()

    if dest.exists():
        if dest.is_file() and same_content(source, dest):
            return rel_dest, STATUS_SKIPPED, "по пути назначения уже есть копия с тем же содержимым"
        return (
            rel_dest,
            STATUS_CONFLICT,
            "имя занято файлом с другим содержимым; оба файла сохранены, решение за координатором",
        )

    dest_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, dest)
    return rel_dest, STATUS_COPIED, "маршрут по расширению или имени, копии ещё не было"


def write_report(rows: list[tuple[str, str, str, str]]) -> None:
    """Перезаписывает report.md: одна строка на входной файл, четыре столбца."""
    lines = [
        "# Отчёт organize.py",
        "",
        "| Исходный путь | Путь назначения | Статус | Причина |",
        "|---|---|---|---|",
    ]
    for rel_source, rel_dest, status, reason in rows:
        lines.append(f"| {rel_source} | {rel_dest} | {status} | {reason} |")
    lines.append("")
    REPORT_PATH.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    if not INPUT_DIR.is_dir():
        print(f"Папка {INPUT_DIR} не найдена.", file=sys.stderr)
        return 1

    sources = sorted((p for p in INPUT_DIR.iterdir() if p.is_file()), key=lambda p: p.name)
    rows: list[tuple[str, str, str, str]] = []
    for source in sources:
        rel_source = source.relative_to(PROJECT_ROOT).as_posix()
        rel_dest, status, reason = process(source)
        rows.append((rel_source, rel_dest, status, reason))
        print(f"{rel_source} -> {rel_dest}: {status}")

    write_report(rows)
    print(f"Готово: файлов обработано {len(rows)}, отчёт записан в {REPORT_PATH.name}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())