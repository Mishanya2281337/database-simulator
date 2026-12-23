#!/usr/bin/env python3
"""Автоматизированные проверки целостности БД (SQLite).

Каждый тест выполняется на копии демонстрационной БД, поэтому рабочая
база не изменяется. Результат сохраняется в docs/test_results.txt.

Запуск: python tools/test_database.py
"""
from __future__ import annotations

import shutil
import sqlite3
import sys
from datetime import datetime, timedelta
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "build" / "waterpark.db"
WORK = ROOT / "build" / "test_work.db"
OUT = ROOT / "docs" / "test_results.txt"

results: list[tuple[str, str, str, str, str]] = []


def fresh() -> sqlite3.Connection:
    shutil.copyfile(SRC, WORK)
    conn = sqlite3.connect(WORK)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def record(case: str, check: str, expected: str, actual: str, ok: bool) -> None:
    results.append((case, check, expected, actual, "PASS" if ok else "FAIL"))
    print(f"[{'PASS' if ok else 'FAIL'}] {case}: {check}")


def expect_error(conn: sqlite3.Connection, sql: str, params: tuple = (), *,
                 case: str, check: str, expected: str) -> None:
    try:
        conn.execute(sql, params)
        conn.commit()
        record(case, check, expected, "операция выполнена без ошибки", False)
    except sqlite3.Error as exc:
        record(case, check, expected, f"отклонено: {exc}", True)
    finally:
        conn.rollback()


def expect_ok(conn: sqlite3.Connection, sql: str, params: tuple = (),
              case: str = "", check: str = "", expected: str = "успешно") -> None:
    try:
        cur = conn.execute(sql, params)
        conn.commit()
        record(case, check, expected, f"успешно, строк: {cur.rowcount}", True)
    except sqlite3.Error as exc:
        conn.rollback()
        record(case, check, expected, f"ошибка: {exc}", False)


def main() -> int:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    now = datetime.now().replace(microsecond=0)

    # ------------------------------------------------------------------
    conn = fresh()
    inc = conn.execute(
        "SELECT id FROM incidents WHERE status='in_progress' ORDER BY id LIMIT 1"
    ).fetchone()[0]
    before = conn.execute("SELECT COUNT(*) FROM incident_events").fetchone()[0]
    try:
        conn.execute("BEGIN IMMEDIATE")
        conn.execute(
            """UPDATE incidents
               SET status='resolved', resolved_at=?, resolution=?
               WHERE id=? AND status='in_progress'""",
            (now.strftime("%Y-%m-%d %H:%M:%S"),
             "Проверка транзакции: работы завершены, угроза устранена.", inc),
        )
        conn.execute(
            """INSERT INTO incident_events
               (incident_id, staff_id, action, comment, created_at)
               VALUES (?, 1, 'resolved', 'Транзакционное решение происшествия', ?)""",
            (inc, now.strftime("%Y-%m-%d %H:%M:%S")),
        )
        conn.commit()
        row = conn.execute(
            "SELECT status, resolved_at IS NOT NULL, resolution IS NOT NULL "
            "FROM incidents WHERE id=?", (inc,)
        ).fetchone()
        after = conn.execute("SELECT COUNT(*) FROM incident_events").fetchone()[0]
        record("T01", "Успешная транзакция: решение происшествия + запись истории",
               "status=resolved, +1 событие",
               f"status={row[0]}, resolved={bool(row[1])}, events {before}→{after}",
               row[0] == "resolved" and row[1] and row[2] and after == before + 1)
    except sqlite3.Error as exc:
        conn.rollback()
        record("T01", "Успешная транзакция", "успешно", f"ошибка: {exc}", False)
    conn.close()

    # ------------------------------------------------------------------
    conn = fresh()
    inc = conn.execute(
        "SELECT id FROM incidents WHERE status='new' ORDER BY id LIMIT 1"
    ).fetchone()[0]
    before = conn.execute("SELECT COUNT(*) FROM incident_events").fetchone()[0]
    status_before = conn.execute(
        "SELECT status FROM incidents WHERE id=?", (inc,)
    ).fetchone()[0]
    rolled = False
    try:
        conn.execute("BEGIN IMMEDIATE")
        conn.execute(
            """INSERT INTO incident_events
               (incident_id, staff_id, action, comment, created_at)
               VALUES (?, 1, 'closed', 'Попытка закрытия без решения', ?)""",
            (inc, now.strftime("%Y-%m-%d %H:%M:%S")),
        )
        # Недопустимый переход new -> closed должен прервать транзакцию
        conn.execute(
            "UPDATE incidents SET status='closed', resolved_at=?, resolution=? WHERE id=?",
            (now.strftime("%Y-%m-%d %H:%M:%S"), "Закрыто ошибочно", inc),
        )
        conn.commit()
        record("T02", "Откат транзакции при недопустимом переходе new→closed",
               "ошибка и откат", "переход не был отклонён", False)
    except sqlite3.Error as exc:
        conn.rollback()
        rolled = True
        after = conn.execute("SELECT COUNT(*) FROM incident_events").fetchone()[0]
        status_after = conn.execute(
            "SELECT status FROM incidents WHERE id=?", (inc,)
        ).fetchone()[0]
        record("T02", "Откат транзакции при недопустимом переходе new→closed",
               "ошибка, событие не сохранено, status=new",
               f"{exc}; events {before}→{after}, status {status_before}→{status_after}",
               after == before and status_after == "new" and rolled)
    conn.close()

    # ------------------------------------------------------------------
    conn = fresh()
    before = conn.execute("SELECT COUNT(*) FROM incidents").fetchone()[0]
    try:
        conn.execute("BEGIN IMMEDIATE")
        conn.execute(
            """INSERT INTO incidents
               (zone_id, type_id, equipment_id, criticality, status,
                description, reported_by, opened_at)
               VALUES (1, 1, NULL, 5, 'new', 'Некорректная критичность', 1, ?)""",
            (now.strftime("%Y-%m-%d %H:%M:%S"),),
        )
        conn.commit()
        record("T03", "Откат при нарушении CHECK criticality", "ошибка",
               "запись сохранена", False)
    except sqlite3.Error as exc:
        conn.rollback()
        after = conn.execute("SELECT COUNT(*) FROM incidents").fetchone()[0]
        record("T03", "Откат при нарушении CHECK criticality", "ошибка, запись не сохранена",
               f"{exc}; incidents {before}→{after}", after == before)
    conn.close()

    # ------------------------------------------------------------------
    conn = fresh()
    row = conn.execute(
        "SELECT id, staff_id, starts_at, ends_at FROM shifts "
        "WHERE starts_at > datetime('now','localtime') ORDER BY starts_at LIMIT 1"
    ).fetchone()
    if row is None:
        record("T04", "Пересечение смен одного сотрудника",
               "отклонено триггером shift_overlap",
               "в демо-базе нет будущих смен (устаревшие демоданные)", False)
    else:
        expect_error(
            conn,
            """INSERT INTO shifts (staff_id, zone_id, starts_at, ends_at)
               VALUES (?, 1, ?, ?)""",
            (row[1], row[2], row[3]),
            case="T04", check="Пересечение смен одного сотрудника",
            expected="отклонено триггером shift_overlap",
        )
    conn.close()

    # ------------------------------------------------------------------
    conn = fresh()
    future = conn.execute(
        "SELECT id FROM shifts WHERE starts_at > datetime('now','localtime') "
        "ORDER BY starts_at LIMIT 1"
    ).fetchone()[0]
    expect_ok(
        conn, "DELETE FROM shifts WHERE id=?", (future,),
        case="T05", check="Удаление будущей смены (разрешено)",
        expected="1 строка удалена",
    )
    conn.close()

    # ------------------------------------------------------------------
    conn = fresh()
    past = conn.execute(
        "SELECT id FROM shifts WHERE ends_at < datetime('now','localtime') "
        "ORDER BY starts_at LIMIT 1"
    ).fetchone()[0]
    expect_error(
        conn, "DELETE FROM shifts WHERE id=?", (past,),
        case="T06", check="Удаление прошедшей смены (запрещено)",
        expected="отклонено триггером shift_delete_forbidden",
    )
    conn.close()

    # ------------------------------------------------------------------
    conn = fresh()
    expect_error(
        conn, "DELETE FROM zones WHERE id=1", (),
        case="T07", check="Удаление зоны со связанными происшествиями",
        expected="отклонено внешним ключом",
    )
    conn.close()

    # ------------------------------------------------------------------
    conn = fresh()
    phone = conn.execute("SELECT phone FROM staff LIMIT 1").fetchone()[0]
    expect_error(
        conn,
        """INSERT INTO staff (full_name, position_id, phone, hired_at, is_active)
           VALUES ('Дубликат Телефона', 1, ?, '2024-01-01', 1)""",
        (phone,),
        case="T08", check="Дублирование уникального телефона",
        expected="отклонено UNIQUE",
    )
    conn.close()

    # ------------------------------------------------------------------
    conn = fresh()
    expect_error(
        conn,
        """INSERT INTO incidents
           (zone_id, type_id, equipment_id, criticality, status,
            description, reported_by, opened_at)
           VALUES (999, 1, NULL, 2, 'new', 'Несуществующая зона', 1, ?)""",
        (now.strftime("%Y-%m-%d %H:%M:%S"),),
        case="T09", check="Ссылка на несуществующую зону",
        expected="отклонено FOREIGN KEY",
    )
    conn.close()

    # ------------------------------------------------------------------
    conn = fresh()
    expect_error(
        conn,
        """INSERT INTO zones (name, zone_type, capacity, area_m2, status, opened_at)
           VALUES ('Тестовая зона', 'pool', 0, 10, 'open', '2024-01-01')""",
        (),
        case="T10", check="Вместимость зоны должна быть больше нуля",
        expected="отклонено CHECK",
    )
    conn.close()

    # ------------------------------------------------------------------
    conn = fresh()
    expect_error(
        conn,
        """INSERT INTO shifts (staff_id, zone_id, starts_at, ends_at)
           VALUES (1, 1, ?, ?)""",
        ((now + timedelta(days=3)).strftime("%Y-%m-%d %H:%M:%S"),
         (now + timedelta(days=3, hours=-2)).strftime("%Y-%m-%d %H:%M:%S")),
        case="T11", check="Окончание смены раньше начала",
        expected="отклонено CHECK starts_at < ends_at",
    )
    conn.close()

    # ------------------------------------------------------------------
    conn = fresh()
    inc = conn.execute(
        "SELECT id FROM incidents WHERE status='new' LIMIT 1"
    ).fetchone()[0]
    expect_error(
        conn, "UPDATE incidents SET status='closed' WHERE id=?", (inc,),
        case="T12", check="Недопустимый переход new→closed",
        expected="отклонено триггером invalid_status_transition",
    )
    conn.close()

    # ------------------------------------------------------------------
    conn = fresh()
    inc = conn.execute("SELECT id FROM incidents LIMIT 1").fetchone()[0]
    expect_error(
        conn, "UPDATE incidents SET zone_id=2 WHERE id=?", (inc,),
        case="T13", check="Изменение зоны зарегистрированного происшествия",
        expected="отклонено триггером incident_facts_are_immutable",
    )
    conn.close()

    # ------------------------------------------------------------------
    conn = fresh()
    inc = conn.execute("SELECT id FROM incidents LIMIT 1").fetchone()[0]
    expect_error(
        conn, "DELETE FROM incidents WHERE id=?", (inc,),
        case="T14", check="Удаление исторического происшествия",
        expected="отклонено триггером incident_delete_forbidden",
    )
    conn.close()

    # ------------------------------------------------------------------
    conn = fresh()
    row = conn.execute(
        "SELECT zone_id, measured_at FROM attendance ORDER BY id LIMIT 1"
    ).fetchone()
    expect_error(
        conn,
        """INSERT INTO attendance (zone_id, measured_at, visitors, source)
           VALUES (?, ?, 10, 'manual')""",
        (row[0], row[1]),
        case="T15", check="Дублирование замера посещаемости",
        expected="отклонено UNIQUE (zone_id, measured_at)",
    )
    conn.close()

    # ------------------------------------------------------------------
    conn = fresh()
    inactive = conn.execute(
        "SELECT id FROM staff WHERE is_active=0 LIMIT 1"
    ).fetchone()[0]
    expect_error(
        conn,
        """INSERT INTO shifts (staff_id, zone_id, starts_at, ends_at)
           VALUES (?, 1, ?, ?)""",
        (inactive,
         (now + timedelta(days=2)).strftime("%Y-%m-%d %H:%M:%S"),
         (now + timedelta(days=2, hours=8)).strftime("%Y-%m-%d %H:%M:%S")),
        case="T16", check="Смена неактивному сотруднику",
        expected="отклонено триггером staff_is_inactive",
    )
    conn.close()

    # ------------------------------------------------------------------
    conn = fresh()
    expect_error(
        conn,
        """INSERT INTO equipment (code, zone_id, kind, installed_at, status)
           VALUES ('BAD-001', 1, 'camera', '2024-01-01', 'active')""",
        (),
        case="T17", check="Формат кода оборудования",
        expected="отклонено CHECK code GLOB",
    )
    conn.close()

    # ------------------------------------------------------------------
    conn = fresh()
    integrity = conn.execute("PRAGMA integrity_check").fetchone()[0]
    fk = conn.execute("PRAGMA foreign_key_check").fetchall()
    counts = conn.execute(
        "SELECT (SELECT COUNT(*) FROM incidents), (SELECT COUNT(*) FROM incident_events), "
        "(SELECT COUNT(*) FROM shifts), (SELECT COUNT(*) FROM attendance)"
    ).fetchone()
    conn.close()
    record("T18", "Целостность демонстрационной БД",
           "integrity_check=ok, FK без нарушений, 64 происшествия",
           f"integrity={integrity}, fk={len(fk)}, counts={counts}",
           integrity == "ok" and not fk and counts[0] == 64)

    # ------------------------------------------------------------------
    conn = fresh()
    closed = conn.execute(
        "SELECT id FROM incidents WHERE status='closed' LIMIT 1"
    ).fetchone()[0]
    expect_error(
        conn,
        "UPDATE incidents SET resolution=? WHERE id=?",
        ("Попытка переписать решение закрытого происшествия.", closed),
        case="T19", check="Решение закрытого происшествия неизменяемо",
        expected="отклонено триггером incident_closed_immutable",
    )
    conn.close()

    # ------------------------------------------------------------------
    conn = fresh()
    event = conn.execute("SELECT id FROM incident_events LIMIT 1").fetchone()[0]
    expect_error(
        conn,
        "UPDATE incident_events SET comment=? WHERE id=?",
        ("Попытка изменить историю.", event),
        case="T20", check="Изменение записи журнала событий запрещено",
        expected="отклонено триггером incident_events_immutable",
    )
    conn.close()

    # ------------------------------------------------------------------
    conn = fresh()
    event = conn.execute("SELECT id FROM incident_events LIMIT 1").fetchone()[0]
    expect_error(
        conn,
        "DELETE FROM incident_events WHERE id=?",
        (event,),
        case="T21", check="Удаление записи журнала событий запрещено",
        expected="отклонено триггером incident_events_delete_forbidden",
    )
    conn.close()

    # ------------------------------------------------------------------
    conn = fresh()
    future = conn.execute(
        "SELECT id FROM shifts WHERE starts_at > datetime('now','localtime') "
        "ORDER BY starts_at LIMIT 1"
    ).fetchone()[0]
    inactive = conn.execute(
        "SELECT id FROM staff WHERE is_active=0 LIMIT 1"
    ).fetchone()[0]
    expect_error(
        conn,
        "UPDATE shifts SET staff_id=? WHERE id=?",
        (inactive, future),
        case="T22", check="Назначение неактивного сотрудника через UPDATE запрещено",
        expected="отклонено триггером staff_is_inactive",
    )
    conn.close()

    # ------------------------------------------------------------------
    conn = fresh()
    foreign_equipment = conn.execute(
        "SELECT id FROM equipment WHERE zone_id <> 1 LIMIT 1"
    ).fetchone()[0]
    expect_error(
        conn,
        """INSERT INTO incidents
           (zone_id, type_id, equipment_id, criticality, status,
            description, reported_by, opened_at)
           VALUES (1, 1, ?, 2, 'new',
                   'Оборудование из чужой зоны', 1, ?)""",
        (foreign_equipment, now.strftime("%Y-%m-%d %H:%M:%S")),
        case="T23", check="Оборудование происшествия относится к его зоне",
        expected="отклонено триггером equipment_zone_mismatch",
    )
    conn.close()

    # ------------------------------------------------------------------
    conn = fresh()
    try:
        conn.execute("BEGIN IMMEDIATE")
        conn.execute(
            """INSERT INTO incidents
               (zone_id, type_id, equipment_id, criticality, status,
                description, reported_by, opened_at)
               VALUES (1, 1, NULL, 2, 'new',
                       'Проверка локального времени', 1, ?)""",
            (now.strftime("%Y-%m-%d %H:%M:%S"),),
        )
        incident = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
        conn.commit()
        age = conn.execute(
            "SELECT duration_minutes FROM v_incident_overview WHERE id=?",
            (incident,),
        ).fetchone()[0]
        record("T24", "Возраст происшествия считается по локальному времени",
               "-1..2 мин (не около -180 мин)", f"{age} мин", -1 <= age <= 2)
    except sqlite3.Error as exc:
        conn.rollback()
        record("T24", "Возраст происшествия считается по локальному времени",
               "-1..2 мин", f"ошибка: {exc}", False)
    conn.close()

    # ------------------------------------------------------------------
    passed = sum(1 for r in results if r[4] == "PASS")
    total = len(results)
    header = [
        "ПРОТОКОЛ АВТОМАТИЗИРОВАННЫХ ПРОВЕРОК БАЗЫ ДАННЫХ",
        "АРМ администратора аквапарка «Волна»",
        f"Дата запуска: {now:%d.%m.%Y %H:%M}",
        f"Всего проверок: {total}, успешно: {passed}, ошибок: {total - passed}",
        "=" * 100,
        "",
    ]
    lines = header[:]
    for case, check, expected, actual, status in results:
        lines.append(f"{case}  [{status}]  {check}")
        lines.append(f"    Ожидаемо:   {expected}")
        lines.append(f"    Фактически: {actual}")
        lines.append("")
    lines += ["=" * 100, f"ИТОГ: {'ВСЕ ПРОВЕРКИ ПРОЙДЕНЫ' if passed == total else 'ЕСТЬ ОШИБКИ'}"]
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(f"\nИтого: {passed}/{total} успешно. Протокол: {OUT}")
    return 0 if passed == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
