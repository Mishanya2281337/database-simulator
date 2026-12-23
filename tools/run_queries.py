#!/usr/bin/env python3
"""Проверка всех SQL-запросов приложения на демонстрационной БД.

Запускает Q01–Q13 и R01–R03 с реальными параметрами, печатает число строк
и первые записи. Используется при подготовке протокола тестирования.
"""
from __future__ import annotations

import re
import shutil
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "build" / "waterpark.db"

NAMES = ["Q01", "Q02", "Q03", "Q04", "Q05", "Q06", "Q07", "Q08", "Q09",
         "Q10", "Q11", "Q12", "Q13", "R01", "R02", "R03"]


def split_statements(text: str) -> list[str]:
    out: list[str] = []
    buf = ""
    for line in text.splitlines(keepends=True):
        buf += line
        if sqlite3.complete_statement(buf):
            stmt = buf.strip()
            buf = ""
            if stmt and not all(
                not ln.strip() or ln.strip().startswith("--") for ln in stmt.splitlines()
            ):
                out.append(stmt)
    return out


def pick(statements: list[str], code: str) -> str:
    for stmt in statements:
        if re.search(rf"--\s*{code}\.", stmt):
            return stmt
    raise KeyError(code)


def main() -> None:
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")

    now = datetime.now().replace(microsecond=0)
    params = {
        "from": (now - timedelta(days=30)).strftime("%Y-%m-%d %H:%M:%S"),
        "to": (now + timedelta(days=1)).strftime("%Y-%m-%d %H:%M:%S"),
        "status": None,
        "query": "Бассейн",
        "zone_type": None,
        "min_count": 1,
        "criticality": None,
        "threshold_min": 120,
        "zone_id": 1,
        "type_id": 1,
        "equipment_id": 1,
        "description": "Проверка регистрации происшествия через SQL",
        "reported_by": 1,
        "opened_at": now.strftime("%Y-%m-%d %H:%M:%S"),
        "id": 1,
        "resolved_at": None,
        "resolution": None,
    }

    qs = split_statements((ROOT / "db" / "03_queries.sql").read_text(encoding="utf-8"))
    rs = split_statements((ROOT / "db" / "04_reports.sql").read_text(encoding="utf-8"))

    for code in NAMES:
        stmt = pick(qs + rs, code)
        # запросы изменения данных на демо-БД не выполняем
        if code in {"Q10", "Q11", "Q12"}:
            print(f"{code}: изменение данных (проверяется в 05_demo_operations.sql)")
            continue
        try:
            rows = conn.execute(stmt, params).fetchall()
        except sqlite3.Error as exc:
            print(f"{code}: ОШИБКА — {exc}")
            raise
        preview = ""
        if rows:
            first = dict(rows[0])
            preview = " | ".join(f"{k}={v}" for k, v in list(first.items())[:4])
        print(f"{code}: {len(rows):>3} строк | {preview}")

    # EXPLAIN QUERY PLAN
    plan = conn.execute(
        """EXPLAIN QUERY PLAN
           SELECT id, opened_at, criticality, zone_name, type_title, duration_minutes
           FROM v_incident_overview
           WHERE status IN ('new', 'in_progress')
           ORDER BY criticality DESC, opened_at"""
    ).fetchall()
    print("EXPLAIN Q13:")
    for row in plan:
        print("   ", tuple(row))

    conn.close()

    # Проверка демонстрационных операций Q10-Q12 на копии базы.
    ops_path = ROOT / "db" / "05_demo_operations.sql"
    copy_path = ROOT / "build" / "demo_operations_check.db"
    shutil.copyfile(DB, copy_path)
    ops_conn = sqlite3.connect(copy_path)
    try:
        ops_conn.executescript(ops_path.read_text(encoding="utf-8"))
        ops_conn.execute("PRAGMA foreign_keys = ON")
        changed = ops_conn.execute(
            "SELECT (SELECT COUNT(*) FROM incidents WHERE description LIKE '%Q10%'), "
            "(SELECT COUNT(*) FROM shifts WHERE note LIKE '%Q12%')"
        ).fetchone()
        print(f"05_demo_operations.sql: выполнено, после отката изменений={changed}")
    finally:
        ops_conn.close()
        copy_path.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
