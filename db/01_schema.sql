-- =====================================================================
--  АРМ администратора аквапарка «Волна»
--  Скрипт создания схемы БД (SQLite 3.35+)
--  Порядок выполнения: 01_schema.sql -> 02_seed.sql
-- =====================================================================

PRAGMA foreign_keys = ON;

-- ---------------------------------------------------------------------
-- 1. Справочник должностей
-- ---------------------------------------------------------------------
CREATE TABLE positions (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    code         TEXT    NOT NULL UNIQUE
                         CHECK (length(trim(code)) BETWEEN 2 AND 20),
    title        TEXT    NOT NULL UNIQUE
                         CHECK (length(trim(title)) BETWEEN 3 AND 80),
    can_manage   INTEGER NOT NULL DEFAULT 0
                         CHECK (can_manage IN (0, 1))
);

-- ---------------------------------------------------------------------
-- 2. Сотрудники
-- ---------------------------------------------------------------------
CREATE TABLE staff (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name    TEXT    NOT NULL
                         CHECK (length(trim(full_name)) BETWEEN 5 AND 120),
    position_id  INTEGER NOT NULL
                         REFERENCES positions (id) ON DELETE RESTRICT ON UPDATE CASCADE,
    phone        TEXT    NOT NULL UNIQUE
                         CHECK (phone GLOB '+7[0-9][0-9][0-9][0-9][0-9][0-9][0-9][0-9][0-9][0-9]'),
    hired_at     TEXT    NOT NULL
                         CHECK (date(hired_at) IS NOT NULL),
    is_active    INTEGER NOT NULL DEFAULT 1
                         CHECK (is_active IN (0, 1))
);

-- ---------------------------------------------------------------------
-- 3. Зоны аквапарка (бассейны, горки, холлы, СПА, детская зона)
-- ---------------------------------------------------------------------
CREATE TABLE zones (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    name         TEXT    NOT NULL UNIQUE
                         CHECK (length(trim(name)) BETWEEN 3 AND 60),
    zone_type    TEXT    NOT NULL
                         CHECK (zone_type IN ('pool', 'slide', 'hall', 'spa', 'kids')),
    capacity     INTEGER NOT NULL
                         CHECK (capacity BETWEEN 1 AND 500),
    area_m2      REAL    NOT NULL
                         CHECK (area_m2 > 0),
    status       TEXT    NOT NULL DEFAULT 'open'
                         CHECK (status IN ('open', 'closed', 'maintenance')),
    opened_at    TEXT    NOT NULL
                         CHECK (date(opened_at) IS NOT NULL)
);

-- ---------------------------------------------------------------------
-- 4. Оборудование (камеры, насосы, датчики, освещение)
-- ---------------------------------------------------------------------
CREATE TABLE equipment (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    code         TEXT    NOT NULL UNIQUE
                         CHECK (code GLOB 'CAM-[0-9][0-9][0-9]'
                             OR code GLOB 'PMP-[0-9][0-9][0-9]'
                             OR code GLOB 'SNS-[0-9][0-9][0-9]'
                             OR code GLOB 'LGT-[0-9][0-9][0-9]'),
    zone_id      INTEGER NOT NULL
                         REFERENCES zones (id) ON DELETE RESTRICT ON UPDATE CASCADE,
    kind         TEXT    NOT NULL
                         CHECK (kind IN ('camera', 'pump', 'sensor', 'lighting')),
    installed_at TEXT    NOT NULL
                         CHECK (date(installed_at) IS NOT NULL),
    status       TEXT    NOT NULL DEFAULT 'active'
                         CHECK (status IN ('active', 'faulty', 'maintenance', 'retired'))
);

-- ---------------------------------------------------------------------
-- 5. Смены сотрудников
-- ---------------------------------------------------------------------
CREATE TABLE shifts (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    staff_id     INTEGER NOT NULL
                         REFERENCES staff (id) ON DELETE RESTRICT ON UPDATE CASCADE,
    zone_id      INTEGER NOT NULL
                         REFERENCES zones (id) ON DELETE RESTRICT ON UPDATE CASCADE,
    starts_at    TEXT    NOT NULL,
    ends_at      TEXT    NOT NULL,
    note         TEXT             CHECK (note IS NULL OR length(note) <= 200),
    CHECK (datetime(starts_at) IS NOT NULL AND datetime(ends_at) IS NOT NULL),
    CHECK (starts_at < ends_at)
);

-- ---------------------------------------------------------------------
-- 6. Справочник типов происшествий
-- ---------------------------------------------------------------------
CREATE TABLE incident_types (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    code                TEXT    NOT NULL UNIQUE
                                CHECK (length(trim(code)) BETWEEN 2 AND 20),
    title               TEXT    NOT NULL UNIQUE
                                CHECK (length(trim(title)) BETWEEN 3 AND 80),
    default_criticality INTEGER NOT NULL
                                CHECK (default_criticality BETWEEN 1 AND 3)
);

-- ---------------------------------------------------------------------
-- 7. Происшествия (основная таблица операций)
-- ---------------------------------------------------------------------
CREATE TABLE incidents (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    zone_id      INTEGER NOT NULL
                         REFERENCES zones (id) ON DELETE RESTRICT ON UPDATE CASCADE,
    type_id      INTEGER NOT NULL
                         REFERENCES incident_types (id) ON DELETE RESTRICT ON UPDATE CASCADE,
    equipment_id INTEGER
                         REFERENCES equipment (id) ON DELETE SET NULL ON UPDATE CASCADE,
    criticality  INTEGER NOT NULL
                         CHECK (criticality BETWEEN 1 AND 3),
    status       TEXT    NOT NULL DEFAULT 'new'
                         CHECK (status IN ('new', 'in_progress', 'resolved', 'closed')),
    description  TEXT    NOT NULL
                         CHECK (length(trim(description)) BETWEEN 5 AND 500),
    reported_by  INTEGER NOT NULL
                         REFERENCES staff (id) ON DELETE RESTRICT ON UPDATE CASCADE,
    opened_at    TEXT    NOT NULL
                         CHECK (datetime(opened_at) IS NOT NULL),
    resolved_at  TEXT,
    resolution   TEXT             CHECK (resolution IS NULL OR length(trim(resolution)) BETWEEN 5 AND 500),
    CHECK (
        (status IN ('resolved', 'closed') AND resolved_at IS NOT NULL AND resolution IS NOT NULL)
        OR
        (status IN ('new', 'in_progress') AND resolved_at IS NULL AND resolution IS NULL)
    ),
    CHECK (resolved_at IS NULL OR resolved_at >= opened_at)
);

-- ---------------------------------------------------------------------
-- 8. История обработки происшествий
-- ---------------------------------------------------------------------
CREATE TABLE incident_events (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    incident_id  INTEGER NOT NULL
                         REFERENCES incidents (id) ON DELETE RESTRICT ON UPDATE CASCADE,
    staff_id     INTEGER NOT NULL
                         REFERENCES staff (id) ON DELETE RESTRICT ON UPDATE CASCADE,
    action       TEXT    NOT NULL
                         CHECK (action IN ('created', 'taken', 'resolved', 'closed', 'reopened', 'commented')),
    comment      TEXT             CHECK (comment IS NULL OR length(comment) <= 300),
    created_at   TEXT    NOT NULL
                         CHECK (datetime(created_at) IS NOT NULL)
);

-- ---------------------------------------------------------------------
-- 9. Замеры посещаемости
-- ---------------------------------------------------------------------
CREATE TABLE attendance (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    zone_id      INTEGER NOT NULL
                         REFERENCES zones (id) ON DELETE RESTRICT ON UPDATE CASCADE,
    measured_at  TEXT    NOT NULL
                         CHECK (datetime(measured_at) IS NOT NULL),
    visitors     INTEGER NOT NULL
                         CHECK (visitors BETWEEN 0 AND 500),
    source       TEXT    NOT NULL
                         CHECK (source IN ('camera', 'manual', 'turnstile')),
    UNIQUE (zone_id, measured_at)
);

-- ---------------------------------------------------------------------
-- 10. Журнал проверок оборудования
-- ---------------------------------------------------------------------
CREATE TABLE equipment_checks (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    equipment_id INTEGER NOT NULL
                         REFERENCES equipment (id) ON DELETE RESTRICT ON UPDATE CASCADE,
    staff_id     INTEGER NOT NULL
                         REFERENCES staff (id) ON DELETE RESTRICT ON UPDATE CASCADE,
    checked_at   TEXT    NOT NULL
                         CHECK (datetime(checked_at) IS NOT NULL),
    result       TEXT    NOT NULL
                         CHECK (result IN ('ok', 'warning', 'failed')),
    comment      TEXT             CHECK (comment IS NULL OR length(comment) <= 300)
);

-- =====================================================================
--  ТРИГГЕРЫ: правила предметной области на уровне БД
-- =====================================================================

-- П3. Допустимые переходы статусов происшествия:
--     new -> in_progress -> resolved -> closed
--     resolved -> in_progress (возврат в работу)
CREATE TRIGGER trg_incident_status_transition
BEFORE UPDATE OF status ON incidents
WHEN NOT (
       (OLD.status = 'new'         AND NEW.status = 'in_progress')
    OR (OLD.status = 'in_progress' AND NEW.status = 'resolved')
    OR (OLD.status = 'resolved'    AND NEW.status = 'closed')
    OR (OLD.status = 'resolved'    AND NEW.status = 'in_progress')
)
BEGIN
    SELECT RAISE(ABORT, 'invalid_status_transition');
END;

-- П4. Ключевые реквизиты происшествия неизменяемы после регистрации
CREATE TRIGGER trg_incident_immutable_facts
BEFORE UPDATE OF zone_id, type_id, opened_at, reported_by ON incidents
BEGIN
    SELECT RAISE(ABORT, 'incident_facts_are_immutable');
END;

-- П5. Происшествия — исторические данные, удаление запрещено
CREATE TRIGGER trg_incident_delete_forbidden
BEFORE DELETE ON incidents
BEGIN
    SELECT RAISE(ABORT, 'incident_delete_forbidden');
END;

-- П6. Смена не может пересекаться с другой сменой того же сотрудника
CREATE TRIGGER trg_shift_no_overlap_insert
BEFORE INSERT ON shifts
WHEN EXISTS (
    SELECT 1 FROM shifts s
    WHERE s.staff_id = NEW.staff_id
      AND NEW.starts_at < s.ends_at
      AND NEW.ends_at   > s.starts_at
)
BEGIN
    SELECT RAISE(ABORT, 'shift_overlap');
END;

CREATE TRIGGER trg_shift_no_overlap_update
BEFORE UPDATE OF staff_id, starts_at, ends_at ON shifts
WHEN EXISTS (
    SELECT 1 FROM shifts s
    WHERE s.staff_id = NEW.staff_id
      AND s.id <> NEW.id
      AND NEW.starts_at < s.ends_at
      AND NEW.ends_at   > s.starts_at
)
BEGIN
    SELECT RAISE(ABORT, 'shift_overlap');
END;

-- П7. Нельзя назначить смену неактивному сотруднику
CREATE TRIGGER trg_shift_active_staff
BEFORE INSERT ON shifts
WHEN (SELECT is_active FROM staff WHERE id = NEW.staff_id) = 0
BEGIN
    SELECT RAISE(ABORT, 'staff_is_inactive');
END;

-- П7a. При изменении смены нельзя назначить её неактивному сотруднику
CREATE TRIGGER trg_shift_active_staff_update
BEFORE UPDATE OF staff_id, zone_id, starts_at, ends_at ON shifts
WHEN (SELECT is_active FROM staff WHERE id = NEW.staff_id) = 0
BEGIN
    SELECT RAISE(ABORT, 'staff_is_inactive');
END;

-- П8. Удалять можно только будущие (ещё не начавшиеся) смены
CREATE TRIGGER trg_shift_delete_future_only
BEFORE DELETE ON shifts
WHEN OLD.starts_at <= datetime('now', 'localtime')
BEGIN
    SELECT RAISE(ABORT, 'shift_delete_forbidden');
END;

-- П9. Решение закрытого происшествия неизменяемо
CREATE TRIGGER trg_incident_closed_immutable
BEFORE UPDATE OF resolution, resolved_at ON incidents
WHEN OLD.status = 'closed'
BEGIN
    SELECT RAISE(ABORT, 'incident_closed_immutable');
END;

-- П10. Журнал событий происшествия доступен только для добавления
CREATE TRIGGER trg_incident_events_immutable
BEFORE UPDATE ON incident_events
BEGIN
    SELECT RAISE(ABORT, 'incident_events_immutable');
END;

CREATE TRIGGER trg_incident_events_delete_forbidden
BEFORE DELETE ON incident_events
BEGIN
    SELECT RAISE(ABORT, 'incident_events_delete_forbidden');
END;

-- П11. Оборудование происшествия должно находиться в его зоне
CREATE TRIGGER trg_incident_equipment_zone_insert
BEFORE INSERT ON incidents
WHEN NEW.equipment_id IS NOT NULL
 AND (SELECT zone_id FROM equipment WHERE id = NEW.equipment_id) <> NEW.zone_id
BEGIN
    SELECT RAISE(ABORT, 'equipment_zone_mismatch');
END;

CREATE TRIGGER trg_incident_equipment_zone_update
BEFORE UPDATE OF zone_id, equipment_id ON incidents
WHEN NEW.equipment_id IS NOT NULL
 AND (SELECT zone_id FROM equipment WHERE id = NEW.equipment_id) <> NEW.zone_id
BEGIN
    SELECT RAISE(ABORT, 'equipment_zone_mismatch');
END;

-- =====================================================================
--  ИНДЕКСЫ
-- =====================================================================

-- Оперативный отчёт: открытые происшествия по статусу и времени
CREATE INDEX idx_incidents_status_opened
    ON incidents (status, opened_at);

-- Карточка зоны и сводный отчёт: происшествия зоны за период
CREATE INDEX idx_incidents_zone_opened
    ON incidents (zone_id, opened_at);

-- Лента событий происшествия
CREATE INDEX idx_events_incident_time
    ON incident_events (incident_id, created_at);

-- Замеры посещаемости зоны за период (последний замер)
CREATE INDEX idx_attendance_zone_time
    ON attendance (zone_id, measured_at);

-- Проверки оборудования (последняя проверка)
CREATE INDEX idx_checks_equipment_time
    ON equipment_checks (equipment_id, checked_at);

-- Смены сотрудника (поиск пересечений и расписание)
CREATE INDEX idx_shifts_staff_start
    ON shifts (staff_id, starts_at);

-- =====================================================================
--  ПРЕДСТАВЛЕНИЯ (VIEW)
-- =====================================================================

-- Оперативный список происшествий с расшифровкой справочников
CREATE VIEW v_incident_overview AS
SELECT
    i.id,
    i.opened_at,
    i.status,
    i.criticality,
    z.id                              AS zone_id,
    z.name                            AS zone_name,
    t.title                           AS type_title,
    s.full_name                       AS reported_by_name,
    i.description,
    i.resolved_at,
    i.resolution,
    (SELECT COUNT(*) FROM incident_events e WHERE e.incident_id = i.id) AS events_count,
    CAST(
        (julianday(COALESCE(i.resolved_at, datetime('now', 'localtime'))) - julianday(i.opened_at)) * 1440
        AS INTEGER
    )                                 AS duration_minutes
FROM incidents i
JOIN zones          z ON z.id = i.zone_id
JOIN incident_types t ON t.id = i.type_id
JOIN staff          s ON s.id = i.reported_by;

-- Текущая загрузка зон по последнему замеру посещаемости
CREATE VIEW v_zone_load AS
SELECT
    z.id          AS zone_id,
    z.name,
    z.zone_type,
    z.capacity,
    z.area_m2,
    z.status,
    COALESCE((
        SELECT a.visitors
        FROM attendance a
        WHERE a.zone_id = z.id
        ORDER BY a.measured_at DESC
        LIMIT 1
    ), 0)         AS visitors,
    ROUND(
        100.0 * COALESCE((
            SELECT a.visitors
            FROM attendance a
            WHERE a.zone_id = z.id
            ORDER BY a.measured_at DESC
            LIMIT 1
        ), 0) / z.capacity,
        1
    )             AS load_percent
FROM zones z;

-- Состояние оборудования: дата последней проверки и просрочка
CREATE VIEW v_equipment_due AS
SELECT
    e.id,
    e.code,
    e.kind,
    e.status,
    z.name        AS zone_name,
    MAX(c.checked_at) AS last_check_at,
    CASE
        WHEN MAX(c.checked_at) IS NULL THEN NULL
        ELSE CAST(julianday('now', 'localtime') - julianday(MAX(c.checked_at)) AS INTEGER)
    END           AS days_since_check
FROM equipment e
JOIN zones z ON z.id = e.zone_id
LEFT JOIN equipment_checks c ON c.equipment_id = e.id
GROUP BY e.id, e.code, e.kind, e.status, z.name;
