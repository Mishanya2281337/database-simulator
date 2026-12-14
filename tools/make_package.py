#!/usr/bin/env python3
"""Сборка итогового архива курсового проекта.

В архив попадают исходный код, SQL-скрипты, документация, инструменты,
Gradle wrapper и готовый APK. Служебные каталоги (.gradle, build, .git)
исключаются.

Запуск: python tools/make_package.py
Результат: dist/АРМ_аквапарка_КП.zip
"""
from __future__ import annotations

import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "dist" / "АРМ_аквапарка_КП.zip"

INCLUDE_FILES = [
    "README.md",
    ".gitignore",
    "build.gradle.kts",
    "settings.gradle.kts",
    "gradle.properties",
    "gradlew",
    "gradlew.bat",
    "app/build.gradle.kts",
    "app/proguard-rules.pro",
]

INCLUDE_DIRS = [
    "app/src",
    "db",
    "docs",
    "tools",
    "gradle/wrapper",
]

EXCLUDE_SUFFIXES = {".pyc"}
EXCLUDE_DIR_NAMES = {"__pycache__", ".gradle", "build", ".git", ".kotlin"}


def iter_project_files() -> list[Path]:
    files: list[Path] = []
    for name in INCLUDE_FILES:
        path = ROOT / name
        if path.is_file():
            files.append(path)
        else:
            print(f"предупреждение: нет файла {name}", file=sys.stderr)

    for name in INCLUDE_DIRS:
        base = ROOT / name
        if not base.exists():
            print(f"предупреждение: нет каталога {name}", file=sys.stderr)
            continue
        for path in base.rglob("*"):
            if not path.is_file():
                continue
            if path.suffix in EXCLUDE_SUFFIXES:
                continue
            if any(part in EXCLUDE_DIR_NAMES for part in path.relative_to(ROOT).parts):
                continue
            if path.name == "waterpark.db" and "build" in path.parts:
                continue
            files.append(path)
    return sorted(set(files))


def main() -> int:
    apk = ROOT / "app" / "build" / "outputs" / "apk" / "debug" / "app-debug.apk"
    if not apk.exists():
        print("APK не найден. Сначала выполните: gradlew.bat assembleDebug", file=sys.stderr)
        return 1

    OUT.parent.mkdir(parents=True, exist_ok=True)
    files = iter_project_files()

    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for path in files:
            archive.write(path, path.relative_to(ROOT).as_posix())
        archive.write(apk, "apk/app-debug.apk")

    size_mb = OUT.stat().st_size / (1024 * 1024)
    print(f"Архив: {OUT}")
    print(f"Файлов: {len(files) + 1}, размер: {size_mb:.1f} МБ")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
