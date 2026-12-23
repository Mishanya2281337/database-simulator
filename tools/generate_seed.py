#!/usr/bin/env python3
"""Генератор демонстрационного наполнения БД АРМ аквапарка.

Данные привязаны к текущей дате (datetime('now')): отчёты за последние
30 дней всегда содержательны. Скрипт детерминирован (фиксированный seed).
Результат: db/02_seed.sql
"""
from __future__ import annotations

import random
from datetime import datetime, timedelta
from pathlib import Path

random.seed(20261214)
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "db" / "02_seed.sql"
NOW = datetime.now().replace(microsecond=0)

def q(value: str | None) -> str:
    if value is None:
        return "NULL"
    return "'" + value.replace("'", "''") + "'"

def ts(dt: datetime) -> str:
    return dt.strftime("%Y-%m-%d %H:%M:%S")

lines: list[str] = []
def w(s: str = "") -> None:
    lines.append(s)

w("-- =====================================================================")
w("--  АРМ администратора аквапарка «Волна»")
w("--  Демонстрационное наполнение (генерируется tools/generate_seed.py)")
w("--  Порядок выполнения: 01_schema.sql -> 02_seed.sql")
w("-- =====================================================================")
w()
w("PRAGMA foreign_keys = ON;")
w("BEGIN TRANSACTION;")
w()

# --- Справочник должностей -------------------------------------------------
positions = [
    ("ADM",   "Администратор аквапарка", 1),
    ("SRADM", "Старший администратор", 1),
    ("RSQ",   "Спасатель", 0),
    ("OPR",   "Оператор видеонаблюдения", 0),
    ("TEC",   "Техник по оборудованию", 0),
    ("CASH",  "Кассир", 0),
]
w("-- 1. Должности")
w("INSERT INTO positions (id, code, title, can_manage) VALUES")
w(",\n".join(f"    ({i}, {q(c)}, {q(t)}, {m})" for i, (c, t, m) in enumerate(positions, 1)) + ";")
w()

# --- Сотрудники ------------------------------------------------------------
staff = [
    ("Смирнова Анна Викторовна", 1, "+375291110001", "2019-04-15", 1),
    ("Ковалёв Дмитрий Сергеевич", 2, "+375291110002", "2020-06-01", 1),
    ("Лебедева Ольга Игоревна", 2, "+375291110003", "2021-02-08", 1),
    ("Морозов Илья Андреевич", 3, "+375291110004", "2020-05-20", 1),
    ("Петрова Мария Сергеевна", 3, "+375291110005", "2021-07-12", 1),
    ("Волков Артём Денисович", 3, "+375291110006", "2022-03-14", 1),
    ("Зайцев Никита Олегович", 3, "+375291110007", "2022-06-30", 1),
    ("Соколова Дарья Павловна", 3, "+375291110008", "2023-01-09", 1),
    ("Кузнецов Максим Игоревич", 3, "+375291110009", "2023-08-21", 1),
    ("Ершов Павел Викторович", 3, "+375291110010", "2024-02-05", 1),
    ("Романова Елена Андреевна", 3, "+375291110011", "2024-05-17", 0),
    ("Гусев Сергей Михайлович", 4, "+375291110012", "2021-11-11", 1),
    ("Белова Ирина Олеговна", 4, "+375291110013", "2022-09-03", 1),
    ("Титов Андрей Валерьевич", 5, "+375291110014", "2019-12-01", 1),
    ("Фомин Кирилл Петрович", 5, "+375291110015", "2023-04-26", 1),
    ("Никитина Софья Дмитриевна", 6, "+375291110016", "2024-07-15", 1),
]
w("-- 2. Сотрудники")
w("INSERT INTO staff (id, full_name, position_id, phone, hired_at, is_active) VALUES")
w(",\n".join(
    f"    ({i}, {q(n)}, {p}, {q(ph)}, {q(h)}, {a})"
    for i, (n, p, ph, h, a) in enumerate(staff, 1)
) + ";")
w()

# --- Зоны ------------------------------------------------------------------
zones = [
    ("Бассейн «Волна»", "pool", 60, 320.0, "open", "2018-06-01"),
    ("Бассейн «Дельфин»", "pool", 40, 210.0, "open", "2018-06-01"),
    ("Горка «Камикадзе»", "slide", 25, 90.0, "open", "2019-05-20"),
    ("Горка «Цунами»", "slide", 30, 120.0, "open", "2019-05-20"),
    ("СПА-зона «Лагуна»", "spa", 20, 150.0, "open", "2020-09-01"),
    ("Главный холл", "hall", 120, 400.0, "open", "2018-06-01"),
    ("Детский городок «Ручеёк»", "kids", 45, 180.0, "open", "2021-06-01"),
    ("Зона отдыха «Пальмы»", "hall", 80, 250.0, "maintenance", "2018-06-01"),
]
w("-- 3. Зоны аквапарка")
w("INSERT INTO zones (id, name, zone_type, capacity, area_m2, status, opened_at) VALUES")
w(",\n".join(
    f"    ({i}, {q(n)}, {q(t)}, {c}, {a}, {q(s)}, {q(o)})"
    for i, (n, t, c, a, s, o) in enumerate(zones, 1)
) + ";")
w()

# --- Оборудование ----------------------------------------------------------
equipment = [
    ("CAM-001", 1, "camera", "2018-06-01", "active"),
    ("CAM-002", 1, "camera", "2018-06-01", "active"),
    ("CAM-003", 2, "camera", "2018-06-01", "active"),
    ("CAM-004", 3, "camera", "2019-05-20", "active"),
    ("CAM-005", 4, "camera", "2019-05-20", "faulty"),
    ("CAM-006", 6, "camera", "2018-06-01", "active"),
    ("CAM-007", 7, "camera", "2021-06-01", "active"),
    ("CAM-008", 8, "camera", "2018-06-01", "retired"),
    ("PMP-001", 1, "pump", "2018-06-01", "active"),
    ("PMP-002", 2, "pump", "2018-06-01", "active"),
    ("PMP-003", 5, "pump", "2020-09-01", "maintenance"),
    ("SNS-001", 1, "sensor", "2018-06-01", "active"),
    ("SNS-002", 5, "sensor", "2020-09-01", "active"),
    ("SNS-003", 7, "sensor", "2021-06-01", "active"),
    ("LGT-001", 6, "lighting", "2018-06-01", "active"),
    ("LGT-002", 8, "lighting", "2018-06-01", "active"),
]
w("-- 4. Оборудование")
w("INSERT INTO equipment (id, code, zone_id, kind, installed_at, status) VALUES")
w(",\n".join(
    f"    ({i}, {q(c)}, {z}, {q(k)}, {q(ins)}, {q(st)})"
    for i, (c, z, k, ins, st) in enumerate(equipment, 1)
) + ";")
w()

# --- Типы происшествий -----------------------------------------------------
types = [
    ("FALL", "Падение посетителя", 2),
    ("DROWN", "Человек в воде вне зоны контроля", 3),
    ("CROWD", "Скопление людей", 2),
    ("SLIP", "Скользкий пол", 1),
    ("EQUIP", "Отказ оборудования", 2),
    ("RULE", "Нарушение правил посещения", 1),
    ("LOST", "Потеря ребёнка", 3),
    ("MED", "Требуется медицинская помощь", 2),
]
w("-- 5. Типы происшествий")
w("INSERT INTO incident_types (id, code, title, default_criticality) VALUES")
w(",\n".join(f"    ({i}, {q(c)}, {q(t)}, {d})" for i, (c, t, d) in enumerate(types, 1)) + ";")
w()

# --- Смены: прошлая неделя и будущая неделя --------------------------------
# Каждый сотрудник не более одной смены в сутки -> пересечений нет by design.
shift_rows: list[tuple] = []
shift_id = 1
for day_offset in range(-10, 8):
    day = (NOW + timedelta(days=day_offset)).replace(hour=0, minute=0, second=0)
    for sid in range(1, len(staff) + 1):
        if sid == 11:  # неактивный спасатель
            continue
        # разные смены: спасатели и операторы работают посменно
        if staff[sid - 1][1] in (3, 4):
            start_h = 8 if (sid + day_offset) % 2 == 0 else 14
            duration = 8
        elif staff[sid - 1][1] == 5:
            start_h = 9
            duration = 8
        else:
            start_h = 10
            duration = 9
        starts = day + timedelta(hours=start_h)
        ends = starts + timedelta(hours=duration)
        zone_id = ((sid + day_offset) % len(zones)) + 1
        shift_rows.append((shift_id, sid, zone_id, ts(starts), ts(ends), None))
        shift_id += 1

w("-- 6. Смены сотрудников (прошлые 10 дней и будущие 7 дней)")
w("INSERT INTO shifts (id, staff_id, zone_id, starts_at, ends_at, note) VALUES")
w(",\n".join(
    f"    ({i}, {s}, {z}, {q(st)}, {q(en)}, {q(note)})"
    for i, s, z, st, en, note in shift_rows
) + ";")
w()

# --- Происшествия и история ------------------------------------------------
descriptions = {
    "FALL": [
        "Посетитель поскользнулся у бортика, жалуется на боль в ноге.",
        "Ребёнок упал на мокром полу возле выхода из бассейна.",
        "Падение на лестнице горки, пострадавший в сознании.",
    ],
    "DROWN": [
        "Видеоаналитика зафиксировала человека в воде после закрытия зоны.",
        "Посетитель заплыл за буйки, спасатель не реагирует на сигнал.",
        "Человек находится в воде без движения у дальнего борта.",
    ],
    "CROWD": [
        "У входа на горку скопилось больше людей, чем допускает норматив.",
        "Очередь в детский городок перекрыла проход к эвакуационному выходу.",
        "Плотное скопление посетителей у волнового бассейна.",
    ],
    "SLIP": [
        "На полу в главном холле обнаружена лужа, скользко.",
        "Не работает обходной дренаж, вода растекается по плитке.",
        "Разлив воды у раздевалок, требуется ограждение.",
    ],
    "EQUIP": [
        "Насос фильтрации издаёт посторонний шум и вибрирует.",
        "Камера наблюдения потеряла связь, изображение отсутствует.",
        "Датчик уровня воды передаёт противоречивые показания.",
    ],
    "RULE": [
        "Посетитель пытается пройти на горку с ребёнком на руках.",
        "Подростки прыгают в бассейн с бортика в запрещённой зоне.",
        "Посетитель пронёс стеклянную посуду в зону бассейна.",
    ],
    "LOST": [
        "Родитель сообщил о пропаже ребёнка 6 лет в детском городке.",
        "Ребёнок потерялся у выхода из СПА-зоны.",
        "Девочка 8 лет не вернулась к родителям после сеанса.",
    ],
    "MED": [
        "Посетителю стало плохо у борта бассейна, нужна помощь медика.",
        "У ребёнка аллергическая реакция, вызвана дежурная медсестра.",
        "Посетитель жалуется на головокружение после горки.",
    ],
}
resolutions = {
    "FALL": "Пострадавшему оказана первая помощь, наложена повязка, вызов медика не потребовался.",
    "DROWN": "Посетитель выведен из воды спасателем, осмотрен медиком, состояние удовлетворительное.",
    "CROWD": "Поток посетителей перераспределён, очередь организована, проход освобождён.",
    "SLIP": "Участок ограждён, вода убрана, установлен знак «Скользкий пол».",
    "EQUIP": "Оборудование переведено в режим обслуживания, вызван техник, узел заменён.",
    "RULE": "С посетителем проведена беседа, нарушение устранено, правила разъяснены.",
    "LOST": "Ребёнок найден в зоне отдыха, передан родителям, проведён инструктаж.",
    "MED": "Дежурный медик оказал помощь, состояние стабильное, госпитализация не потребовалась.",
}
actions_comments = {
    "taken": "Принято в работу дежурным администратором.",
    "resolved": "Мероприятия выполнены, угроза устранена.",
    "closed": "Проверено старшим администратором, происшествие закрыто.",
    "reopened": "Обнаружены новые обстоятельства, происшествие возвращено в работу.",
}

status_plan = (
    [("new", 10)] +
    [("in_progress", 12)] +
    [("resolved", 16)] +
    [("closed", 26)]
)
statuses = [s for s, n in status_plan for _ in range(n)]
random.shuffle(statuses)

incident_rows = []
event_rows = []
event_id = 1

for i, status in enumerate(statuses, 1):
    # Зона 8 («Пальмы») на обслуживании и намеренно не имеет происшествий:
    # это нужно для демонстрации запроса Q09 (NOT EXISTS).
    zone_id = random.randint(1, 7)
    zone_type = zones[zone_id - 1][1]
    # Тип происшествия должен соответствовать типу зоны: в холле не может
    # произойти «человек в воде», а на горке — «скользкий пол у раздевалок».
    allowed_codes = {
        "pool": {"DROWN", "CROWD", "SLIP", "FALL", "RULE", "MED", "LOST", "EQUIP"},
        "slide": {"FALL", "CROWD", "SLIP", "RULE", "MED", "LOST", "EQUIP"},
        "hall": {"SLIP", "CROWD", "RULE", "LOST", "MED", "EQUIP"},
        "spa": {"SLIP", "MED", "RULE", "EQUIP", "CROWD"},
        "kids": {"LOST", "FALL", "CROWD", "RULE", "MED", "SLIP"},
    }[zone_type]
    allowed_type_ids = [n for n, (code, _, _) in enumerate(types, 1) if code in allowed_codes]
    type_id = random.choice(allowed_type_ids)
    type_code = types[type_id - 1][0]
    criticality = types[type_id - 1][2]
    if random.random() < 0.18:
        criticality = random.choice([1, 2, 3])
    equipment_id: str | None = None
    if type_code == "EQUIP" or random.random() < 0.25:
        candidates = [idx for idx, e in enumerate(equipment, 1) if e[1] == zone_id]
        if candidates:
            equipment_id = str(random.choice(candidates))

    if status == "new":
        days_ago = random.uniform(0.02, 2.0)
    elif status == "in_progress":
        days_ago = random.uniform(0.1, 5.0)
    elif status == "resolved":
        days_ago = random.uniform(2.0, 15.0)
    else:
        days_ago = random.uniform(15.0, 30.0)

    opened = NOW - timedelta(days=days_ago)
    reported_by = random.choice([1, 2, 3, 12, 13])
    descr = random.choice(descriptions[type_code])

    resolved_at = None
    resolution = None
    if status in ("resolved", "closed"):
        work_minutes = random.randint(12, 180)
        resolved_dt = opened + timedelta(minutes=work_minutes)
        if resolved_dt > NOW - timedelta(minutes=5):
            resolved_dt = NOW - timedelta(minutes=5)
        resolved_at = ts(resolved_dt)
        resolution = resolutions[type_code]

    incident_rows.append(
        f"    ({i}, {zone_id}, {type_id}, {q(equipment_id)}, {criticality}, {q(status)}, "
        f"{q(descr)}, {reported_by}, {q(ts(opened))}, "
        f"{q(resolved_at) if resolved_at else 'NULL'}, {q(resolution) if resolution else 'NULL'})"
    )

    # история: created всегда
    event_rows.append(
        f"    ({event_id}, {i}, {reported_by}, 'created', "
        f"{q('Происшествие зарегистрировано в АРМ администратора.')}, {q(ts(opened))})"
    )
    event_id += 1

    if status in ("in_progress", "resolved", "closed"):
        taken_dt = opened + timedelta(minutes=random.randint(3, 25))
        event_rows.append(
            f"    ({event_id}, {i}, {random.choice([1, 2, 3])}, 'taken', "
            f"{q(actions_comments['taken'])}, {q(ts(taken_dt))})"
        )
        event_id += 1

    if status in ("resolved", "closed"):
        event_rows.append(
            f"    ({event_id}, {i}, {random.choice([4, 5, 6, 7, 8, 9, 10])}, 'resolved', "
            f"{q(actions_comments['resolved'])}, {q(resolved_at)})"
        )
        event_id += 1

    if status == "closed":
        closed_dt = datetime.strptime(resolved_at, "%Y-%m-%d %H:%M:%S") + timedelta(
            minutes=random.randint(5, 60)
        )
        if closed_dt > NOW:
            closed_dt = NOW - timedelta(minutes=1)
        event_rows.append(
            f"    ({event_id}, {i}, {random.choice([2, 3])}, 'closed', "
            f"{q(actions_comments['closed'])}, {q(ts(closed_dt))})"
        )
        event_id += 1

w("-- 7. Происшествия (64 операции за последние 30 дней)")
w("INSERT INTO incidents (id, zone_id, type_id, equipment_id, criticality, status, "
  "description, reported_by, opened_at, resolved_at, resolution) VALUES")
w(",\n".join(incident_rows) + ";")
w()

w("-- 8. История обработки происшествий")
w("INSERT INTO incident_events (id, incident_id, staff_id, action, comment, created_at) VALUES")
w(",\n".join(event_rows) + ";")
w()

# --- Посещаемость: 45 дней x 8 зон x 3 замера ------------------------------
attendance_rows = []
aid = 1
for day_offset in range(-44, 1):
    day = (NOW + timedelta(days=day_offset)).replace(hour=0, minute=0, second=0)
    # лёгкий недельный цикл: выходные загруженнее
    weekday_factor = 1.18 if day.weekday() >= 5 else 1.0
    for zid, (_, _, capacity, _, status, _) in enumerate(zones, 1):
        for hour in (10, 14, 18):
            base = capacity * (0.28 + 0.30 * ((day_offset + hour + zid * 3) % 7) / 6)
            visitors = int(base * weekday_factor + ((zid * 7 + hour * 3 + day_offset) % 9))
            visitors = max(0, min(visitors, 500))
            # в проблемном отчёте нужны зоны с перегрузкой
            if zid in (1, 6) and hour == 14 and (day_offset % 11 == 0):
                visitors = min(500, int(capacity * 1.12))
            measured = day + timedelta(hours=hour, minutes=5)
            if measured > NOW:
                continue
            source = "camera" if hour != 18 else "turnstile"
            attendance_rows.append(
                f"    ({aid}, {zid}, {q(ts(measured))}, {visitors}, {q(source)})"
            )
            aid += 1

w("-- 9. Замеры посещаемости (45 дней, 3 замера в день)")
w("INSERT INTO attendance (id, zone_id, measured_at, visitors, source) VALUES")
w(",\n".join(attendance_rows) + ";")
w()

# --- Проверки оборудования -------------------------------------------------
check_rows = []
cid = 1
for eid, (_, _, _, _, estatus) in enumerate(equipment, 1):
    # у части оборудования последняя проверка была давно -> просрочка
    overdue = eid % 5 == 0 or estatus in ("faulty", "maintenance")
    offsets = [95, 60, 7] if not overdue else [120, 75, 45]
    for n, days in enumerate(offsets):
        checked = NOW - timedelta(days=days, hours=(eid + n) % 5)
        result = "ok"
        if estatus == "faulty" and n == 2:
            result = "failed"
        elif overdue and n == 2:
            result = "warning"
        comment = {
            "ok": "Плановый осмотр, замечаний нет.",
            "warning": "Обнаружены незначительные отклонения, требуется повторная проверка.",
            "failed": "Оборудование неисправно, выведено из эксплуатации.",
        }[result]
        check_rows.append(
            f"    ({cid}, {eid}, {14 if n % 2 == 0 else 15}, {q(ts(checked))}, "
            f"{q(result)}, {q(comment)})"
        )
        cid += 1

w("-- 10. Журнал проверок оборудования")
w("INSERT INTO equipment_checks (id, equipment_id, staff_id, checked_at, result, comment) VALUES")
w(",\n".join(check_rows) + ";")
w()

w("COMMIT;")
w()
w("-- Проверка наполнения:")
w("-- SELECT 'positions', COUNT(*) FROM positions")
w("-- UNION ALL SELECT 'staff', COUNT(*) FROM staff")
w("-- UNION ALL SELECT 'zones', COUNT(*) FROM zones")
w("-- UNION ALL SELECT 'equipment', COUNT(*) FROM equipment")
w("-- UNION ALL SELECT 'shifts', COUNT(*) FROM shifts")
w("-- UNION ALL SELECT 'incidents', COUNT(*) FROM incidents")
w("-- UNION ALL SELECT 'incident_events', COUNT(*) FROM incident_events")
w("-- UNION ALL SELECT 'attendance', COUNT(*) FROM attendance")
w("-- UNION ALL SELECT 'equipment_checks', COUNT(*) FROM equipment_checks;")

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
print(f"written {OUT} ({len(lines)} lines)")
print(f"incidents={len(incident_rows)}, events={len(event_rows)}, "
      f"attendance={len(attendance_rows)}, shifts={len(shift_rows)}, checks={len(check_rows)}")
