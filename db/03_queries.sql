-- =====================================================================
--  АРМ администратора аквапарка «Волна»
--  12 обязательных SQL-запросов приложения
--  Параметры обозначены как :name; примеры значений — в комментариях.
--  Категория каждого запроса указана в шапке (по требованиям КП).
-- =====================================================================

-- ---------------------------------------------------------------------
-- Q01. ВЫБОРКА С УСЛОВИЯМИ И СОРТИРОВКОЙ (1/2)
-- Назначение: список происшествий за период с фильтром по статусу.
-- Параметры: :from, :to — границы периода; :status — статус или NULL.
-- Используется: экран «Происшествия», фильтр «Статус» + период.
-- ---------------------------------------------------------------------
SELECT id,
       opened_at,
       status,
       criticality,
       zone_name,
       type_title,
       description,
       events_count
FROM v_incident_overview
WHERE opened_at >= :from
  AND opened_at <  :to
  AND (:status IS NULL OR status = :status)
ORDER BY criticality DESC, opened_at DESC;

-- ---------------------------------------------------------------------
-- Q02. ВЫБОРКА С УСЛОВИЯМИ И СОРТИРОВКОЙ (2/2)
-- Назначение: поиск зон по названию и типу, сортировка по загрузке.
-- Параметры: :query — фрагмент названия; :zone_type — тип или NULL.
-- Используется: экран «Зоны», строка поиска и фильтр типа.
-- ---------------------------------------------------------------------
SELECT zone_id,
       name,
       zone_type,
       capacity,
       visitors,
       load_percent,
       status
FROM v_zone_load
WHERE (:zone_type IS NULL OR zone_type = :zone_type)
  AND (:query IS NULL OR name LIKE '%' || :query || '%')
ORDER BY load_percent DESC, name;

-- ---------------------------------------------------------------------
-- Q03. СОЕДИНЕНИЕ ТАБЛИЦ (1/3)
-- Назначение: происшествия с расшифровкой зоны, типа и автора.
-- Параметры: :from, :to.
-- Используется: сводный отчёт и экспорт CSV.
-- ---------------------------------------------------------------------
SELECT i.id,
       i.opened_at,
       z.name        AS zone_name,
       t.title       AS type_title,
       s.full_name   AS reported_by,
       i.criticality,
       i.status,
       i.resolved_at
FROM incidents      i
JOIN zones          z ON z.id = i.zone_id
JOIN incident_types t ON t.id = i.type_id
JOIN staff          s ON s.id = i.reported_by
WHERE i.opened_at >= :from
  AND i.opened_at <  :to
ORDER BY i.opened_at DESC;

-- ---------------------------------------------------------------------
-- Q04. СОЕДИНЕНИЕ ТАБЛИЦ (2/3)
-- Назначение: график смен на неделю с должностями и зонами.
-- Параметры: :from, :to.
-- Используется: экран «Смены».
-- ---------------------------------------------------------------------
SELECT sh.id,
       sh.starts_at,
       sh.ends_at,
       st.full_name,
       p.title       AS position_title,
       z.name        AS zone_name,
       sh.note
FROM shifts    sh
JOIN staff     st ON st.id = sh.staff_id
JOIN positions p  ON p.id = st.position_id
JOIN zones     z  ON z.id = sh.zone_id
WHERE sh.ends_at  >= :from
  AND sh.starts_at <  :to
ORDER BY sh.starts_at, st.full_name;

-- ---------------------------------------------------------------------
-- Q05. СОЕДИНЕНИЕ ТАБЛИЦ (3/3, ЧЕТЫРЕ ТАБЛИЦЫ)
-- Назначение: оборудование, его зона, последние проверки и проверяющий.
-- Параметры: нет (ограничение 100 строк для мобильного экрана).
-- Используется: проблемный отчёт, карточка оборудования.
-- ---------------------------------------------------------------------
SELECT e.code,
       e.kind,
       e.status,
       z.name         AS zone_name,
       c.checked_at,
       c.result,
       st.full_name   AS checked_by
FROM equipment e
JOIN zones z ON z.id = e.zone_id
LEFT JOIN equipment_checks c
       ON c.id = (
           SELECT c2.id
           FROM equipment_checks c2
           WHERE c2.equipment_id = e.id
           ORDER BY c2.checked_at DESC, c2.id DESC
           LIMIT 1
       )
LEFT JOIN staff st ON st.id = c.staff_id
WHERE e.status <> 'retired'
ORDER BY c.checked_at DESC
LIMIT 100;

-- ---------------------------------------------------------------------
-- Q06. АГРЕГИРОВАНИЕ И ГРУППИРОВКА (1/2, С HAVING)
-- Назначение: сводка происшествий по зонам за период; зоны с числом
-- происшествий не меньше :min_count. Среднее время решения — в минутах.
-- Параметры: :from, :to, :min_count.
-- Используется: сводный отчёт «Происшествия по зонам».
-- ---------------------------------------------------------------------
SELECT z.name,
       COUNT(*)                                                   AS total,
       SUM(CASE WHEN i.criticality = 3 THEN 1 ELSE 0 END)         AS critical_total,
       SUM(CASE WHEN i.status IN ('resolved', 'closed') THEN 1 ELSE 0 END) AS resolved_total,
       ROUND(AVG(CASE
                     WHEN i.resolved_at IS NOT NULL
                     THEN (julianday(i.resolved_at) - julianday(i.opened_at)) * 1440
                 END), 1)                                          AS avg_resolution_min
FROM incidents i
JOIN zones z ON z.id = i.zone_id
WHERE i.opened_at >= :from
  AND i.opened_at <  :to
GROUP BY z.id, z.name
HAVING COUNT(*) >= CAST(:min_count AS INTEGER)
ORDER BY total DESC, z.name;

-- ---------------------------------------------------------------------
-- Q07. АГРЕГИРОВАНИЕ И ГРУППИРОВКА (2/2)
-- Назначение: пиковая и средняя посещаемость по зонам и дням; только
-- дни, когда пик превысил 80 % вместимости.
-- Параметры: :from, :to.
-- Используется: сводный отчёт «Посещаемость».
-- ---------------------------------------------------------------------
SELECT z.name,
       date(a.measured_at)      AS day,
       MAX(a.visitors)          AS peak_visitors,
       ROUND(AVG(a.visitors), 1) AS avg_visitors,
       z.capacity
FROM attendance a
JOIN zones z ON z.id = a.zone_id
WHERE a.measured_at >= :from
  AND a.measured_at <  :to
GROUP BY z.id, z.name, date(a.measured_at)
HAVING MAX(a.visitors) > z.capacity * 0.8
ORDER BY day DESC, peak_visitors DESC;

-- ---------------------------------------------------------------------
-- Q08. ПОДЗАПРОС / CTE
-- Назначение: нагрузка сотрудников по обработке происшествий за период.
-- CTE считает действия, внешний запрос добавляет ФИО и должность.
-- Параметры: :from, :to.
-- Используется: сводный отчёт «Нагрузка сотрудников».
-- ---------------------------------------------------------------------
WITH handling AS (
    SELECT e.staff_id,
           COUNT(*)                        AS actions_total,
           COUNT(DISTINCT e.incident_id)   AS incidents_total
    FROM incident_events e
    WHERE e.action IN ('taken', 'resolved', 'closed')
      AND e.created_at >= :from
      AND e.created_at <  :to
    GROUP BY e.staff_id
)
SELECT s.full_name,
       p.title,
       h.actions_total,
       h.incidents_total
FROM handling h
JOIN staff     s ON s.id = h.staff_id
JOIN positions p ON p.id = s.position_id
ORDER BY h.actions_total DESC, s.full_name
LIMIT 10;

-- ---------------------------------------------------------------------
-- Q09. ПОИСК ОТСУТСТВУЮЩИХ СВЯЗЕЙ (NOT EXISTS)
-- Назначение: зоны, где за период не зарегистрировано ни одного
-- происшествия (кандидаты на проверку регламента обхода).
-- Параметры: :from, :to.
-- Используется: проблемный отчёт «Зоны без наблюдения».
-- ---------------------------------------------------------------------
SELECT z.name,
       z.zone_type,
       z.status
FROM zones z
WHERE NOT EXISTS (
    SELECT 1
    FROM incidents i
    WHERE i.zone_id = z.id
      AND i.opened_at >= :from
      AND i.opened_at <  :to
)
ORDER BY z.name;

-- ---------------------------------------------------------------------
-- Q10. ИЗМЕНЕНИЕ ДАННЫХ: INSERT
-- Назначение: регистрация происшествия. Приложение выполняет INSERT
-- incidents и INSERT incident_events в одной транзакции.
-- Параметры: все значения.
-- ---------------------------------------------------------------------
INSERT INTO incidents
    (zone_id, type_id, equipment_id, criticality, status,
     description, reported_by, opened_at)
VALUES
    (:zone_id, :type_id, :equipment_id, :criticality, 'new',
     :description, :reported_by, :opened_at);

-- ---------------------------------------------------------------------
-- Q11. ИЗМЕНЕНИЕ ДАННЫХ: UPDATE
-- Назначение: перевод происшествия в работу / решение / закрытие.
-- Проверка допустимости перехода — триггер trg_incident_status_transition.
-- Параметры: :id, :status, :resolved_at, :resolution.
-- ---------------------------------------------------------------------
UPDATE incidents
SET status      = :status,
    resolved_at = :resolved_at,
    resolution  = :resolution
WHERE id = :id;

-- ---------------------------------------------------------------------
-- Q12. ИЗМЕНЕНИЕ ДАННЫХ: DELETE (разрешённое правило П8)
-- Назначение: отмена ещё не начавшейся смены. Прошедшие смены удалять
-- нельзя (триггер trg_shift_delete_future_only).
-- Параметры: :id.
-- ---------------------------------------------------------------------
DELETE FROM shifts
WHERE id = :id
  AND starts_at > datetime('now', 'localtime');

-- ---------------------------------------------------------------------
-- Q13. ИСПОЛЬЗОВАНИЕ ПРЕДСТАВЛЕНИЯ + ИНДЕКСА (дополнительно)
-- Назначение: оперативный список открытых происшествий. Индекс
-- idx_incidents_status_opened покрывает условия status/opened_at.
-- Параметры: нет.
-- ---------------------------------------------------------------------
SELECT id, opened_at, criticality, zone_name, type_title, duration_minutes
FROM v_incident_overview
WHERE status IN ('new', 'in_progress')
ORDER BY criticality DESC, opened_at;

-- План выполнения Q13 (демонстрация использования индекса):
EXPLAIN QUERY PLAN
SELECT id, opened_at, criticality, zone_name, type_title, duration_minutes
FROM v_incident_overview
WHERE status IN ('new', 'in_progress')
ORDER BY criticality DESC, opened_at;
