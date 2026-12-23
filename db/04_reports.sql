-- =====================================================================
--  АРМ администратора аквапарка «Волна»
--  Три обязательных отчёта (SQL-запросы приложения)
-- =====================================================================

-- ---------------------------------------------------------------------
-- R01. ОПЕРАТИВНЫЙ ОТЧЁТ «Открытые происшествия»
-- Пользователь: администратор смены.
-- Назначение: текущее состояние работы, незавершённые происшествия.
-- Параметры: :criticality — критичность (1..3) или NULL (точное совпадение).
-- Сортировка: критичность по убыванию, затем самые давние сверху.
-- Показатели: возраст происшествия в минутах, ответственный (кто взял).
-- ---------------------------------------------------------------------
SELECT i.id,
       i.opened_at,
       z.name        AS zone_name,
       t.title       AS type_title,
       i.criticality,
       i.status,
       s.full_name   AS reported_by,
       (SELECT st.full_name
          FROM incident_events e
          JOIN staff st ON st.id = e.staff_id
         WHERE e.incident_id = i.id
           AND e.action = 'taken'
         ORDER BY e.created_at DESC
         LIMIT 1)    AS assignee,
       CAST((julianday('now', 'localtime') - julianday(i.opened_at)) * 1440 AS INTEGER) AS age_minutes
FROM incidents i
JOIN zones          z ON z.id = i.zone_id
JOIN incident_types t ON t.id = i.type_id
JOIN staff          s ON s.id = i.reported_by
WHERE i.status IN ('new', 'in_progress')
  AND (:criticality IS NULL OR i.criticality = CAST(:criticality AS INTEGER))
ORDER BY i.criticality DESC, i.opened_at ASC;

-- ---------------------------------------------------------------------
-- R02. СВОДНЫЙ ОТЧЁТ «Итоги по зонам за период»
-- Пользователь: администратор / старший администратор.
-- Назначение: итоги и агрегированные показатели за период.
-- Параметры: :from, :to — начало и конец периода (включительно/искл.).
-- Показатели: всего происшествий, завершено, открыто, среднее время
-- решения (мин), пиковая посещаемость за период.
-- ---------------------------------------------------------------------
SELECT z.name,
       COUNT(i.id)                                                          AS total,
       SUM(CASE WHEN i.status IN ('resolved', 'closed') THEN 1 ELSE 0 END)  AS resolved_total,
       SUM(CASE WHEN i.status IN ('new', 'in_progress') THEN 1 ELSE 0 END)  AS open_total,
       ROUND(AVG(CASE
                     WHEN i.resolved_at IS NOT NULL
                     THEN (julianday(i.resolved_at) - julianday(i.opened_at)) * 1440
                 END), 1)                                                   AS avg_resolution_min,
       COALESCE((
           SELECT MAX(a.visitors)
           FROM attendance a
           WHERE a.zone_id = z.id
             AND a.measured_at >= :from
             AND a.measured_at <  :to
       ), 0)                                                                AS peak_visitors
FROM zones z
LEFT JOIN incidents i
       ON i.zone_id = z.id
      AND i.opened_at >= :from
      AND i.opened_at <  :to
GROUP BY z.id, z.name
ORDER BY total DESC, z.name;

-- ---------------------------------------------------------------------
-- R03. ПРОБЛЕМНЫЙ ОТЧЁТ «Требуют вмешательства»
-- Пользователь: старший администратор.
-- Назначение: записи, нарушающие правила предметной области:
--   1) зона перегружена по последнему замеру (visitors > capacity);
--   2) открытое происшествие не решено дольше :threshold_min минут;
--   3) оборудование не проверялось более 30 дней (или не проверялось).
-- Параметры: :threshold_min — порог просрочки происшествия, минут.
-- Сортировка: сначала критичные проблемы (priority 1).
-- ---------------------------------------------------------------------
WITH problems AS (
    SELECT 1 AS priority,
           'Перегрузка зоны' AS problem_type,
           z.name            AS object_name,
           'Посетителей ' || z.visitors || ' при вместимости ' || z.capacity AS detail,
           CAST(z.load_percent AS TEXT) || ' %' AS metric
    FROM v_zone_load z
    WHERE z.visitors > z.capacity

    UNION ALL

    SELECT 2,
           'Просроченное происшествие',
           '№' || i.id || ' — ' || z.name,
           t.title || ', критичность ' || i.criticality,
           CAST(CAST((julianday('now', 'localtime') - julianday(i.opened_at)) * 1440 AS INTEGER) AS TEXT) || ' мин'
    FROM incidents i
    JOIN zones          z ON z.id = i.zone_id
    JOIN incident_types t ON t.id = i.type_id
    WHERE i.status IN ('new', 'in_progress')
      AND (julianday('now', 'localtime') - julianday(i.opened_at)) * 1440 > CAST(:threshold_min AS INTEGER)

    UNION ALL

    SELECT 3,
           'Просроченная проверка',
           e.code || ' — ' || e.zone_name,
           'Последняя проверка: ' || COALESCE(e.last_check_at, 'нет данных'),
           COALESCE(CAST(e.days_since_check AS TEXT) || ' дн.', '—')
    FROM v_equipment_due e
    WHERE e.status <> 'retired'
      AND (e.days_since_check IS NULL OR e.days_since_check > 30)
)
SELECT problem_type,
       object_name,
       detail,
       metric
FROM problems
ORDER BY priority, object_name;
