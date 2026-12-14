#!/usr/bin/env python3
"""Генерация QR-кода репозитория проекта.

Запуск: python tools/make_qr.py
Результат: docs/diagrams/github_qr.png
"""
from __future__ import annotations

from pathlib import Path

import segno

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "diagrams" / "github_qr.png"
URL = "https://github.com/Mishanya2281337/database-simulator"


def main() -> None:
    qr = segno.make(URL, error="h")
    qr.save(OUT, scale=14, border=3, dark="#000000", light="#FFFFFF")
    print(f"QR-код: {OUT}")
    print(f"Содержимое: {URL}")


if __name__ == "__main__":
    main()
