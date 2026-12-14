#!/usr/bin/env python3
"""Сборка демонстрационной БД из SQL-скриптов.

Использование:
    python tools/build_db.py

Результат:
    app/src/main/assets/databases/waterpark.db
    build/waterpark.db (копия для проверок и сдачи)
"""
from __future__ import annotations

import shutil
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCHEMA = ROOT / "db" / "01_schema.sql"
SEED = ROOT / "db" / "02_seed.sql"
ASSET = ROOT / "app" / "src" / "main" / "assets" / "databases" / "waterpark.db"
BUILD = ROOT / "build" / "waterpark.db"


def build(target: Path) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        target.unlink()
    conn = sqlite3.connect(target)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(SCHEMA.read_text(encoding="utf-8"))
    conn.executescript(SEED.read_text(encoding="utf-8"))
    conn.execute("PRAGMA user_version = 1")
    conn.commit()

    integrity = conn.execute("PRAGMA integrity_check").fetchone()[0]
    fk_errors = conn.execute("PRAGMA foreign_key_check").fetchall()
    counts = {
        table: conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        for table in (
            "positions", "staff", "zones", "equipment", "shifts",
            "incident_types", "incidents", "incident_events",
            "attendance", "equipment_checks",
        )
    }
    conn.close()

    print(f"DB: {target}")
    print(f"integrity_check: {integrity}")
    print(f"foreign_key_check: {'OK' if not fk_errors else fk_errors}")
    for table, count in counts.items():
        print(f"  {table:<18} {count:>5}")

    if integrity != "ok" or fk_errors:
        raise SystemExit("Ошибка целостности БД")


if __name__ == "__main__":
    build(BUILD)
    ASSET.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(BUILD, ASSET)
    print(f"asset: {ASSET}")
