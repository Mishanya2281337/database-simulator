package ru.waterpark.admin.data

import android.content.ContentValues
import android.database.Cursor
import android.database.sqlite.SQLiteConstraintException
import android.database.sqlite.SQLiteDatabase
import android.database.sqlite.SQLiteException
import ru.waterpark.admin.util.Formats
import java.time.LocalDateTime

/**
 * Все обращения приложения к БД сосредоточены здесь.
 *
 * Запросы написаны на SQL (без ORM), чтобы был виден каждый шаг работы
 * с реляционной базой: соединения, агрегаты, представления, транзакции.
 */
class WaterparkRepository(private val databaseManager: DatabaseManager) {

    private fun db(): SQLiteDatabase = databaseManager.database()

    // ------------------------------------------------------------------
    // Главный экран
    // ------------------------------------------------------------------

    fun dashboardStats(): DashboardStats {
        db().rawQuery(
            """
            SELECT
              (SELECT COUNT(*) FROM incidents WHERE status IN ('new','in_progress')),
              (SELECT COUNT(*) FROM incidents
                WHERE status IN ('new','in_progress') AND criticality = 3),
              (SELECT COUNT(*) FROM v_zone_load WHERE visitors > capacity),
              (SELECT COUNT(*) FROM v_equipment_due
                WHERE status <> 'retired'
                  AND (days_since_check IS NULL OR days_since_check > 30)),
              (SELECT COUNT(*) FROM incidents
                WHERE date(opened_at) = date('now','localtime')),
              (SELECT COUNT(*) FROM staff WHERE is_active = 1)
            """.trimIndent(),
            null
        ).use { c ->
            c.moveToFirst()
            return DashboardStats(
                openIncidents = c.getInt(0),
                criticalIncidents = c.getInt(1),
                overloadedZones = c.getInt(2),
                overdueEquipment = c.getInt(3),
                todayIncidents = c.getInt(4),
                activeStaff = c.getInt(5)
            )
        }
    }

    fun recentIncidents(limit: Int = 6): List<IncidentSummary> {
        db().rawQuery(
            """
            SELECT id, opened_at, status, criticality, zone_name, type_title,
                   description, duration_minutes, events_count
            FROM v_incident_overview
            ORDER BY opened_at DESC
            LIMIT ?
            """.trimIndent(),
            arrayOf(limit.toString())
        ).use { c -> return c.mapIncidents() }
    }

    // ------------------------------------------------------------------
    // Происшествия: поиск, фильтры, карточка, история
    // ------------------------------------------------------------------

    fun incidents(
        status: String? = null,
        minCriticality: Int? = null,
        search: String? = null,
        sort: IncidentSort = IncidentSort.NEWEST,
        from: String = lastDaysFrom(30),
        to: String = tomorrow()
    ): List<IncidentSummary> {
        val where = StringBuilder("WHERE opened_at >= ? AND opened_at < ?")
        val args = mutableListOf(from, to)

        if (status != null) {
            where.append(" AND status = ?")
            args.add(status)
        }
        if (minCriticality != null) {
            where.append(" AND criticality >= ?")
            args.add(minCriticality.toString())
        }
        if (!search.isNullOrBlank()) {
            where.append(
                " AND (zone_name LIKE ? ESCAPE '\\' OR type_title LIKE ? ESCAPE '\\' " +
                    "OR description LIKE ? ESCAPE '\\')"
            )
            val pattern = likeArg(search)
            args.add(pattern)
            args.add(pattern)
            args.add(pattern)
        }

        val order = when (sort) {
            IncidentSort.NEWEST -> "opened_at DESC"
            IncidentSort.CRITICALITY -> "criticality DESC, opened_at DESC"
            IncidentSort.DURATION -> "duration_minutes DESC, opened_at DESC"
        }

        db().rawQuery(
            """
            SELECT id, opened_at, status, criticality, zone_name, type_title,
                   description, duration_minutes, events_count
            FROM v_incident_overview
            $where
            ORDER BY $order
            LIMIT 300
            """.trimIndent(),
            args.toTypedArray()
        ).use { c -> return c.mapIncidents() }
    }

    fun incident(id: Long): IncidentDetails? {
        db().rawQuery(
            """
            SELECT i.id, i.zone_id, z.name, i.type_id, t.title, e.code,
                   i.criticality, i.status, i.description, s.full_name,
                   i.opened_at, i.resolved_at, i.resolution,
                   CAST((julianday(COALESCE(i.resolved_at, datetime('now')))
                         - julianday(i.opened_at)) * 1440 AS INTEGER)
            FROM incidents i
            JOIN zones z          ON z.id = i.zone_id
            JOIN incident_types t ON t.id = i.type_id
            JOIN staff s          ON s.id = i.reported_by
            LEFT JOIN equipment e ON e.id = i.equipment_id
            WHERE i.id = ?
            """.trimIndent(),
            arrayOf(id.toString())
        ).use { c ->
            if (!c.moveToFirst()) return null
            return IncidentDetails(
                id = c.getLong(0),
                zoneId = c.getLong(1),
                zoneName = c.getString(2),
                typeId = c.getLong(3),
                typeTitle = c.getString(4),
                equipmentCode = c.stringOrNull(5),
                criticality = c.getInt(6),
                status = c.getString(7),
                description = c.getString(8),
                reportedByName = c.getString(9),
                openedAt = c.getString(10),
                resolvedAt = c.stringOrNull(11),
                resolution = c.stringOrNull(12),
                durationMinutes = c.getLong(13)
            )
        }
    }

    fun events(incidentId: Long): List<IncidentEvent> {
        db().rawQuery(
            """
            SELECT e.id, e.action, s.full_name, e.comment, e.created_at
            FROM incident_events e
            JOIN staff s ON s.id = e.staff_id
            WHERE e.incident_id = ?
            ORDER BY e.created_at, e.id
            """.trimIndent(),
            arrayOf(incidentId.toString())
        ).use { c ->
            val list = mutableListOf<IncidentEvent>()
            while (c.moveToNext()) {
                list.add(
                    IncidentEvent(
                        id = c.getLong(0),
                        action = c.getString(1),
                        staffName = c.getString(2),
                        comment = c.stringOrNull(3),
                        createdAt = c.getString(4)
                    )
                )
            }
            return list
        }
    }

    fun incidentTypes(): List<IncidentType> {
        db().rawQuery(
            "SELECT id, code, title, default_criticality FROM incident_types ORDER BY title",
            null
        ).use { c ->
            val list = mutableListOf<IncidentType>()
            while (c.moveToNext()) {
                list.add(
                    IncidentType(
                        id = c.getLong(0),
                        code = c.getString(1),
                        title = c.getString(2),
                        defaultCriticality = c.getInt(3)
                    )
                )
            }
            return list
        }
    }

    fun createIncident(
        zoneId: Long,
        typeId: Long,
        equipmentId: Long?,
        criticality: Int,
        description: String,
        reportedBy: Long = CURRENT_ADMIN_ID
    ): Long = transaction {
        val now = Formats.nowDb()
        val values = ContentValues().apply {
            put("zone_id", zoneId)
            put("type_id", typeId)
            if (equipmentId != null) put("equipment_id", equipmentId) else putNull("equipment_id")
            put("criticality", criticality)
            put("status", "new")
            put("description", description.trim())
            put("reported_by", reportedBy)
            put("opened_at", now)
        }
        val id = db().insertOrThrow("incidents", null, values)

        val event = ContentValues().apply {
            put("incident_id", id)
            put("staff_id", reportedBy)
            put("action", "created")
            put("comment", "Происшествие зарегистрировано в АРМ администратора.")
            put("created_at", now)
        }
        db().insertOrThrow("incident_events", null, event)
        id
    }

    fun takeIncident(id: Long, staffId: Long = CURRENT_ADMIN_ID) = statusAction(
        id = id,
        fromStatus = "new",
        sql = "UPDATE incidents SET status = 'in_progress' WHERE id = ? AND status = 'new'",
        action = "taken",
        comment = "Принято в работу дежурным администратором."
    )

    fun resolveIncident(
        id: Long,
        resolution: String,
        staffId: Long = CURRENT_ADMIN_ID
    ) {
        if (resolution.trim().length < 5) {
            throw DomainException("Опишите решение происшествия (не менее 5 символов).")
        }
        val now = Formats.nowDb()
        transaction {
            val changed = db().compileStatement(
                "UPDATE incidents SET status = 'resolved', resolved_at = ?, resolution = ? " +
                    "WHERE id = ? AND status = 'in_progress'"
            ).use { st ->
                st.bindString(1, now)
                st.bindString(2, resolution.trim())
                st.bindLong(3, id)
                st.executeUpdateDelete()
            }
            if (changed == 0) {
                throw DomainException("Происшествие уже изменилось. Обновите карточку.")
            }
            insertEvent(id, staffId, "resolved", resolution.trim(), now)
        }
    }

    fun closeIncident(id: Long, staffId: Long = CURRENT_ADMIN_ID) = statusAction(
        id = id,
        fromStatus = "resolved",
        sql = "UPDATE incidents SET status = 'closed' WHERE id = ? AND status = 'resolved'",
        action = "closed",
        comment = "Проверено старшим администратором, происшествие закрыто."
    )

    fun reopenIncident(id: Long, reason: String, staffId: Long = CURRENT_ADMIN_ID) {
        val now = Formats.nowDb()
        transaction {
            val changed = db().compileStatement(
                "UPDATE incidents SET status = 'in_progress', resolved_at = NULL, resolution = NULL " +
                    "WHERE id = ? AND status = 'resolved'"
            ).use { st ->
                st.bindLong(1, id)
                st.executeUpdateDelete()
            }
            if (changed == 0) {
                throw DomainException("Вернуть в работу можно только решённое происшествие.")
            }
            insertEvent(id, staffId, "reopened", reason.ifBlank { "Возвращено в работу." }, now)
        }
    }

    fun addComment(id: Long, text: String, staffId: Long = CURRENT_ADMIN_ID) {
        if (text.trim().length < 3) throw DomainException("Комментарий слишком короткий.")
        insertEvent(id, staffId, "commented", text.trim(), Formats.nowDb())
    }

    fun deleteIncident(id: Long) {
        try {
            db().delete("incidents", "id = ?", arrayOf(id.toString()))
        } catch (e: SQLiteException) {
            throw DomainException(friendly(e))
        }
    }

    private fun statusAction(
        id: Long,
        fromStatus: String,
        sql: String,
        action: String,
        comment: String,
        staffId: Long = CURRENT_ADMIN_ID
    ) {
        val now = Formats.nowDb()
        transaction {
            val changed = db().compileStatement(sql).use { st ->
                st.bindLong(1, id)
                st.executeUpdateDelete()
            }
            if (changed == 0) {
                throw DomainException("Статус происшествия уже изменился. Обновите карточку.")
            }
            insertEvent(id, staffId, action, comment, now)
        }
    }

    private fun insertEvent(
        incidentId: Long,
        staffId: Long,
        action: String,
        comment: String?,
        at: String
    ) {
        val values = ContentValues().apply {
            put("incident_id", incidentId)
            put("staff_id", staffId)
            put("action", action)
            put("comment", comment)
            put("created_at", at)
        }
        db().insertOrThrow("incident_events", null, values)
    }

    // ------------------------------------------------------------------
    // Зоны и оборудование
    // ------------------------------------------------------------------

    fun zones(type: String? = null, search: String? = null): List<Zone> {
        val where = StringBuilder("WHERE 1 = 1")
        val args = mutableListOf<String>()
        if (type != null) {
            where.append(" AND zone_type = ?")
            args.add(type)
        }
        if (!search.isNullOrBlank()) {
            where.append(" AND name LIKE ? ESCAPE '\\'")
            args.add(likeArg(search))
        }
        db().rawQuery(
            """
            SELECT zone_id, name, zone_type, capacity, area_m2, status, visitors, load_percent
            FROM v_zone_load
            $where
            ORDER BY load_percent DESC, name
            """.trimIndent(),
            args.toTypedArray()
        ).use { c ->
            val list = mutableListOf<Zone>()
            while (c.moveToNext()) {
                list.add(
                    Zone(
                        id = c.getLong(0),
                        name = c.getString(1),
                        zoneType = c.getString(2),
                        capacity = c.getInt(3),
                        areaM2 = c.getDouble(4),
                        status = c.getString(5),
                        visitors = c.getInt(6),
                        loadPercent = c.getDouble(7)
                    )
                )
            }
            return list
        }
    }

    fun equipmentForZone(zoneId: Long): List<Equipment> {
        db().rawQuery(
            """
            SELECT id, code, kind, zone_id
            FROM equipment
            WHERE zone_id = ? AND status <> 'retired'
            ORDER BY code
            """.trimIndent(),
            arrayOf(zoneId.toString())
        ).use { c ->
            val list = mutableListOf<Equipment>()
            while (c.moveToNext()) {
                list.add(
                    Equipment(
                        id = c.getLong(0),
                        code = c.getString(1),
                        kind = c.getString(2),
                        zoneId = c.getLong(3)
                    )
                )
            }
            return list
        }
    }

    fun updateZone(id: Long, capacity: Int, status: String) {
        if (capacity !in 1..500) {
            throw DomainException("Вместимость должна быть от 1 до 500 человек.")
        }
        try {
            val values = ContentValues().apply {
                put("capacity", capacity)
                put("status", status)
            }
            val changed = db().update("zones", values, "id = ?", arrayOf(id.toString()))
            if (changed == 0) throw DomainException("Зона не найдена.")
        } catch (e: SQLiteException) {
            throw DomainException(friendly(e))
        }
    }

    fun addZone(name: String, type: String, capacity: Int, area: Double): Long {
        if (name.trim().length < 3) throw DomainException("Название зоны слишком короткое.")
        if (capacity !in 1..500) throw DomainException("Вместимость должна быть от 1 до 500.")
        if (area <= 0) throw DomainException("Площадь должна быть больше нуля.")
        try {
            val values = ContentValues().apply {
                put("name", name.trim())
                put("zone_type", type)
                put("capacity", capacity)
                put("area_m2", area)
                put("status", "open")
                put("opened_at", Formats.todayDb())
            }
            return db().insertOrThrow("zones", null, values)
        } catch (e: SQLiteException) {
            throw DomainException(friendly(e))
        }
    }

    fun deleteZone(id: Long) {
        try {
            val changed = db().delete("zones", "id = ?", arrayOf(id.toString()))
            if (changed == 0) throw DomainException("Зона не найдена.")
        } catch (e: SQLiteException) {
            throw DomainException(friendly(e))
        }
    }

    // ------------------------------------------------------------------
    // Сотрудники и смены
    // ------------------------------------------------------------------

    fun staff(): List<Staff> {
        db().rawQuery(
            """
            SELECT s.id, s.full_name, p.title, s.is_active
            FROM staff s
            JOIN positions p ON p.id = s.position_id
            ORDER BY s.is_active DESC, s.full_name
            """.trimIndent(),
            null
        ).use { c ->
            val list = mutableListOf<Staff>()
            while (c.moveToNext()) {
                list.add(
                    Staff(
                        id = c.getLong(0),
                        fullName = c.getString(1),
                        position = c.getString(2),
                        isActive = c.getInt(3) == 1
                    )
                )
            }
            return list
        }
    }

    fun shifts(from: String, to: String): List<Shift> {
        db().rawQuery(
            """
            SELECT sh.id, st.full_name, p.title, z.name, sh.starts_at, sh.ends_at, sh.note
            FROM shifts sh
            JOIN staff st     ON st.id = sh.staff_id
            JOIN positions p  ON p.id = st.position_id
            JOIN zones z      ON z.id = sh.zone_id
            WHERE sh.ends_at >= ? AND sh.starts_at < ?
            ORDER BY sh.starts_at, st.full_name
            """.trimIndent(),
            arrayOf(from, to)
        ).use { c ->
            val list = mutableListOf<Shift>()
            while (c.moveToNext()) {
                list.add(
                    Shift(
                        id = c.getLong(0),
                        staffName = c.getString(1),
                        position = c.getString(2),
                        zoneName = c.getString(3),
                        startsAt = c.getString(4),
                        endsAt = c.getString(5),
                        note = c.stringOrNull(6)
                    )
                )
            }
            return list
        }
    }

    fun addShift(staffId: Long, zoneId: Long, start: LocalDateTime, hours: Int): Long {
        if (hours !in 1..12) throw DomainException("Длительность смены — от 1 до 12 часов.")
        val end = start.plusHours(hours.toLong())
        try {
            val values = ContentValues().apply {
                put("staff_id", staffId)
                put("zone_id", zoneId)
                put("starts_at", start.format(DB_DATE_TIME))
                put("ends_at", end.format(DB_DATE_TIME))
            }
            return db().insertOrThrow("shifts", null, values)
        } catch (e: SQLiteException) {
            throw DomainException(friendly(e))
        }
    }

    fun deleteShift(id: Long) {
        try {
            val changed = db().delete("shifts", "id = ?", arrayOf(id.toString()))
            if (changed == 0) throw DomainException("Смена не найдена.")
        } catch (e: SQLiteException) {
            throw DomainException(friendly(e))
        }
    }

    // ------------------------------------------------------------------
    // Отчёты
    // ------------------------------------------------------------------

    fun reportOperational(minCriticality: Int?): ReportData {
        val rows = mutableListOf<List<String>>()
        val filter = if (minCriticality == null) "" else "AND i.criticality >= ?"
        val args = if (minCriticality == null) null else arrayOf(minCriticality.toString())
        db().rawQuery(
            """
            SELECT i.id, i.opened_at, z.name, t.title, i.criticality, i.status,
                   (SELECT st.full_name
                      FROM incident_events e
                      JOIN staff st ON st.id = e.staff_id
                     WHERE e.incident_id = i.id AND e.action = 'taken'
                     ORDER BY e.created_at DESC LIMIT 1),
                   CAST((julianday('now') - julianday(i.opened_at)) * 1440 AS INTEGER)
            FROM incidents i
            JOIN zones z          ON z.id = i.zone_id
            JOIN incident_types t ON t.id = i.type_id
            WHERE i.status IN ('new', 'in_progress')
              $filter
            ORDER BY i.criticality DESC, i.opened_at ASC
            """.trimIndent(),
            args
        ).use { c ->
            while (c.moveToNext()) {
                rows.add(
                    listOf(
                        "№${c.getLong(0)}",
                        Formats.ui(c.getString(1)),
                        c.getString(2),
                        c.getString(3),
                        Formats.criticalityLabel(c.getInt(4)),
                        Formats.statusLabel(c.getString(5)),
                        c.stringOrNull(6) ?: "не назначен",
                        "${c.getLong(7)} мин"
                    )
                )
            }
        }
        return ReportData(
            title = "Оперативный отчёт",
            subtitle = if (minCriticality == null) {
                "Все незавершённые происшествия на текущий момент"
            } else {
                "Незавершённые происшествия критичности от ${Formats.criticalityLabel(minCriticality)}"
            },
            headers = listOf(
                "Происшествие", "Открыто", "Зона", "Тип",
                "Критичность", "Статус", "Ответственный", "Возраст"
            ),
            rows = rows
        )
    }

    fun reportSummary(from: String, to: String): ReportData {
        val rows = mutableListOf<List<String>>()
        db().rawQuery(
            """
            SELECT z.name,
                   COUNT(i.id),
                   SUM(CASE WHEN i.status IN ('resolved','closed') THEN 1 ELSE 0 END),
                   SUM(CASE WHEN i.status IN ('new','in_progress') THEN 1 ELSE 0 END),
                   ROUND(AVG(CASE WHEN i.resolved_at IS NOT NULL
                        THEN (julianday(i.resolved_at) - julianday(i.opened_at)) * 1440
                        END), 1),
                   COALESCE((SELECT MAX(a.visitors) FROM attendance a
                             WHERE a.zone_id = z.id
                               AND a.measured_at >= ?
                               AND a.measured_at < ?), 0)
            FROM zones z
            LEFT JOIN incidents i
                   ON i.zone_id = z.id
                  AND i.opened_at >= ?
                  AND i.opened_at < ?
            GROUP BY z.id, z.name
            ORDER BY COUNT(i.id) DESC, z.name
            """.trimIndent(),
            arrayOf(from, to, from, to)
        ).use { c ->
            while (c.moveToNext()) {
                rows.add(
                    listOf(
                        c.getString(0),
                        c.getInt(1).toString(),
                        c.getInt(2).toString(),
                        c.getInt(3).toString(),
                        c.stringOrNull(4) ?: "—",
                        c.getInt(5).toString()
                    )
                )
            }
        }
        return ReportData(
            title = "Сводный отчёт",
            subtitle = "Итоги по зонам за период ${Formats.uiDate(from)} — ${Formats.uiDate(to)}",
            headers = listOf(
                "Зона", "Всего", "Решено", "Открыто",
                "Среднее решение, мин", "Пик посетителей"
            ),
            rows = rows
        )
    }

    fun reportProblems(thresholdMinutes: Int): ReportData {
        val rows = mutableListOf<List<String>>()
        db().rawQuery(
            """
            WITH problems AS (
                SELECT 1 AS priority, 'Перегрузка зоны' AS problem_type,
                       z.name AS object_name,
                       'Посетителей ' || z.visitors || ' при вместимости ' || z.capacity AS detail,
                       CAST(z.load_percent AS TEXT) || ' %' AS metric
                FROM v_zone_load z
                WHERE z.visitors > z.capacity

                UNION ALL

                SELECT 2, 'Просроченное происшествие',
                       '№' || i.id || ' — ' || z.name,
                       t.title || ', критичность ' || i.criticality,
                       CAST(CAST((julianday('now') - julianday(i.opened_at)) * 1440 AS INTEGER) AS TEXT) || ' мин'
                FROM incidents i
                JOIN zones z          ON z.id = i.zone_id
                JOIN incident_types t ON t.id = i.type_id
                WHERE i.status IN ('new', 'in_progress')
                  AND (julianday('now') - julianday(i.opened_at)) * 1440 > CAST(? AS INTEGER)

                UNION ALL

                SELECT 3, 'Просроченная проверка',
                       e.code || ' — ' || e.zone_name,
                       'Последняя проверка: ' || COALESCE(e.last_check_at, 'нет данных'),
                       COALESCE(CAST(e.days_since_check AS TEXT) || ' дн.', '—')
                FROM v_equipment_due e
                WHERE e.status <> 'retired'
                  AND (e.days_since_check IS NULL OR e.days_since_check > 30)
            )
            SELECT problem_type, object_name, detail, metric
            FROM problems
            ORDER BY priority, object_name
            """.trimIndent(),
            arrayOf(thresholdMinutes.toString())
        ).use { c ->
            while (c.moveToNext()) {
                rows.add(
                    listOf(
                        c.getString(0),
                        c.getString(1),
                        c.getString(2),
                        c.getString(3)
                    )
                )
            }
        }
        return ReportData(
            title = "Проблемный отчёт",
            subtitle = "Перегрузка зон, происшествия старше $thresholdMinutes мин, " +
                "проверки оборудования старше 30 дней",
            headers = listOf("Тип проблемы", "Объект", "Детали", "Показатель"),
            rows = rows
        )
    }

    // ------------------------------------------------------------------
    // Служебное
    // ------------------------------------------------------------------

    fun dbStats(): DbStats {
        val file = databaseManager.databaseFile()
        val version = db().rawQuery("PRAGMA user_version", null).use { c ->
            if (c.moveToFirst()) c.getInt(0) else 0
        }
        val tables = listOf(
            "positions", "staff", "zones", "equipment", "shifts",
            "incident_types", "incidents", "incident_events",
            "attendance", "equipment_checks"
        ).map { table ->
            val count = db().rawQuery("SELECT COUNT(*) FROM $table", null).use { c ->
                if (c.moveToFirst()) c.getInt(0) else 0
            }
            table to count
        }
        val incidents = db().rawQuery("SELECT COUNT(*) FROM incidents", null).use { c ->
            if (c.moveToFirst()) c.getInt(0) else 0
        }
        val events = db().rawQuery("SELECT COUNT(*) FROM incident_events", null).use { c ->
            if (c.moveToFirst()) c.getInt(0) else 0
        }
        return DbStats(
            path = file.absolutePath,
            sizeKb = file.length() / 1024,
            version = version,
            tables = tables,
            incidents = incidents,
            events = events
        )
    }

    fun resetDemoData() {
        databaseManager.resetDemoData()
    }

    fun close() = databaseManager.close()

    // ------------------------------------------------------------------
    // Вспомогательные методы
    // ------------------------------------------------------------------

    private inline fun <T> transaction(block: () -> T): T {
        val db = db()
        db.beginTransaction()
        return try {
            val result = block()
            db.setTransactionSuccessful()
            result
        } finally {
            db.endTransaction()
        }
    }

    private fun Cursor.mapIncidents(): List<IncidentSummary> {
        val list = mutableListOf<IncidentSummary>()
        while (moveToNext()) {
            list.add(
                IncidentSummary(
                    id = getLong(0),
                    openedAt = getString(1),
                    status = getString(2),
                    criticality = getInt(3),
                    zoneName = getString(4),
                    typeTitle = getString(5),
                    description = getString(6),
                    durationMinutes = getLong(7),
                    eventsCount = getInt(8)
                )
            )
        }
        return list
    }

    private fun Cursor.stringOrNull(index: Int): String? =
        if (isNull(index)) null else getString(index)

    private fun likeArg(value: String): String {
        val escaped = value
            .replace("\\", "\\\\")
            .replace("%", "\\%")
            .replace("_", "\\_")
        return "%$escaped%"
    }

    private fun friendly(e: SQLiteException): String {
        val message = e.message ?: ""
        return when {
            message.contains("shift_overlap") ->
                "У сотрудника уже есть смена, пересекающаяся по времени."
            message.contains("staff_is_inactive") ->
                "Нельзя назначить смену неактивному сотруднику."
            message.contains("shift_delete_forbidden") ->
                "Прошедшую смену удалять нельзя: она хранится в истории."
            message.contains("invalid_status_transition") ->
                "Недопустимый переход статуса происшествия."
            message.contains("incident_facts_are_immutable") ->
                "Зона, тип и время регистрации происшествия не изменяются."
            message.contains("incident_delete_forbidden") ->
                "Происшествия являются историческими данными и не удаляются."
            message.contains("FOREIGN KEY") ->
                "Нельзя удалить запись: с ней связаны другие данные."
            message.contains("UNIQUE") && message.contains("zones.name") ->
                "Зона с таким названием уже существует."
            message.contains("UNIQUE") && message.contains("staff.phone") ->
                "Сотрудник с таким телефоном уже существует."
            message.contains("UNIQUE") ->
                "Такая запись уже существует."
            message.contains("CHECK") && message.contains("capacity") ->
                "Вместимость зоны должна быть от 1 до 500."
            message.contains("CHECK") ->
                "Значение не соответствует ограничениям базы данных."
            else -> "Ошибка базы данных: ${e.message}"
        }
    }

    companion object {
        /** Текущий администратор смены (локальный однопользовательский АРМ). */
        const val CURRENT_ADMIN_ID = 1L

        private val DB_DATE_TIME = java.time.format.DateTimeFormatter
            .ofPattern("yyyy-MM-dd HH:mm:ss")

        private fun lastDaysFrom(days: Long): String =
            LocalDateTime.now().minusDays(days)
                .format(DB_DATE_TIME)

        private fun tomorrow(): String =
            LocalDateTime.now().plusDays(1).toLocalDate()
                .atStartOfDay().format(DB_DATE_TIME)
    }
}

enum class IncidentSort(val label: String) {
    NEWEST("Сначала новые"),
    CRITICALITY("По критичности"),
    DURATION("По длительности")
}
