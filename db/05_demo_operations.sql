-- =====================================================================
--  АРМ администратора аквапарка «Волна»
--  Демонстрационные операции изменения данных и транзакции
--  (Q10 INSERT, Q11 UPDATE, Q12 DELETE)
--
--  Скрипт безопасен для демонстрационной базы: изменения выполняются
--  в одной транзакции и в конце откатываются (ROLLBACK), чтобы состав
--  строк в build/waterpark.db и app assets не менялся.
--  Для применения операций замените ROLLBACK на COMMIT.
-- =====================================================================

PRAGMA foreign_keys = ON;

BEGIN IMMEDIATE;

-- Контекст демонстрации: идентификатор созданного происшествия.
CREATE TEMP TABLE IF NOT EXISTS demo_ctx (incident_id INTEGER);
DELETE FROM demo_ctx;

-- Q10 (INSERT): регистрация происшествия и события «создано» одной транзакцией.
-- Зона 1 и оборудование CAM-001 (id = 1) принадлежат одной зоне.
INSERT INTO incidents
    (zone_id, type_id, equipment_id, criticality, status,
     description, reported_by, opened_at)
VALUES
    (1, 1, 1, 2, 'new',
     'Демонстрационная регистрация происшествия (Q10).', 1,
     datetime('now', 'localtime'));

INSERT INTO demo_ctx (incident_id)
VALUES (last_insert_rowid());

INSERT INTO incident_events
    (incident_id, staff_id, action, comment, created_at)
SELECT incident_id, 1, 'created', 'Происшествие зарегистрировано (Q10).',
       datetime('now', 'localtime')
FROM demo_ctx;

-- Q11 (UPDATE): жизненный цикл new -> in_progress -> resolved -> closed.
UPDATE incidents
SET status = 'in_progress'
WHERE id = (SELECT incident_id FROM demo_ctx)
  AND status = 'new';

INSERT INTO incident_events
    (incident_id, staff_id, action, comment, created_at)
SELECT incident_id, 1, 'taken', 'Взято в работу (Q11).',
       datetime('now', 'localtime')
FROM demo_ctx;

UPDATE incidents
SET status = 'resolved',
    resolved_at = datetime('now', 'localtime'),
    resolution = 'Демонстрационное решение происшествия (Q11).'
WHERE id = (SELECT incident_id FROM demo_ctx)
  AND status = 'in_progress';

INSERT INTO incident_events
    (incident_id, staff_id, action, comment, created_at)
SELECT incident_id, 1, 'resolved', 'Решение зафиксировано (Q11).',
       datetime('now', 'localtime')
FROM demo_ctx;

UPDATE incidents
SET status = 'closed'
WHERE id = (SELECT incident_id FROM demo_ctx)
  AND status = 'resolved';

INSERT INTO incident_events
    (incident_id, staff_id, action, comment, created_at)
SELECT incident_id, 1, 'closed', 'Происшествие закрыто (Q11).',
       datetime('now', 'localtime')
FROM demo_ctx;

-- Q12 (DELETE): отмена будущей смены. Сначала создаётся временная
-- будущая смена (за пределами демонстрационного расписания), затем
-- она удаляется запросом Q12. Прошедшие смены удалить нельзя.
INSERT INTO shifts (staff_id, zone_id, starts_at, ends_at, note)
VALUES
    (16, 6,
     datetime('now', 'localtime', 'start of day', '+20 days', '+10 hours'),
     datetime('now', 'localtime', 'start of day', '+20 days', '+18 hours'),
     'Временная смена для демонстрации Q12');

DELETE FROM shifts
WHERE note = 'Временная смена для демонстрации Q12'
  AND starts_at > datetime('now', 'localtime');

-- Контроль результатов демонстрации (до отката).
SELECT
    (SELECT status FROM incidents
      WHERE id = (SELECT incident_id FROM demo_ctx)) AS incident_status,
    (SELECT COUNT(*) FROM incident_events
      WHERE incident_id = (SELECT incident_id FROM demo_ctx)) AS events_count,
    (SELECT COUNT(*) FROM shifts
      WHERE note = 'Временная смена для демонстрации Q12') AS temp_shift_left;

-- Негативные сценарии (не выполняются, чтобы не прерывать скрипт):
--   UPDATE incidents SET resolution = 'Изменение' WHERE status = 'closed';
--     -> incident_closed_immutable
--   UPDATE incident_events SET comment = 'Изменение';
--     -> incident_events_immutable
--   DELETE FROM incident_events;
--     -> incident_events_delete_forbidden
--   INSERT INTO incidents (..., equipment_id = 2) для зоны 1;
--     -> equipment_zone_mismatch

ROLLBACK;

DROP TABLE IF EXISTS demo_ctx;
