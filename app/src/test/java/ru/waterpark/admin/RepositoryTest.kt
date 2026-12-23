package ru.waterpark.admin

import android.content.Context
import androidx.test.core.app.ApplicationProvider
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config
import org.robolectric.annotation.SQLiteMode
import ru.waterpark.admin.data.CsvExporter
import ru.waterpark.admin.data.DatabaseManager
import ru.waterpark.admin.data.DomainException
import ru.waterpark.admin.data.IncidentSort
import ru.waterpark.admin.data.WaterparkRepository
import ru.waterpark.admin.util.Formats
import java.time.LocalDate
import java.time.LocalDateTime
import java.time.LocalTime

/**
 * Интеграционные тесты слоя данных на реальной SQLite (Robolectric).
 * Проверяют те же запросы и ограничения, что используются в приложении.
 */
@RunWith(RobolectricTestRunner::class)
@Config(sdk = [34])
@SQLiteMode(SQLiteMode.Mode.NATIVE)
class RepositoryTest {

    private lateinit var context: Context
    private lateinit var manager: DatabaseManager
    private lateinit var repository: WaterparkRepository

    @Before
    fun setUp() {
        context = ApplicationProvider.getApplicationContext()
        manager = DatabaseManager(context)
        manager.resetDemoData()
        repository = WaterparkRepository(manager)
    }

    @After
    fun tearDown() {
        manager.close()
    }

    @Test
    fun `dashboard returns seeded statistics`() {
        val stats = repository.dashboardStats()
        assertTrue(stats.openIncidents > 0)
        assertTrue(stats.activeStaff >= 10)
        assertTrue(stats.todayIncidents >= 0)
        assertTrue(repository.recentIncidents().isNotEmpty())
    }

    @Test
    fun `incidents support status filter search and sorting`() {
        val all = repository.incidents(sort = IncidentSort.NEWEST)
        assertEquals(64, all.size)

        val open = repository.incidents(status = "new")
        assertTrue(open.isNotEmpty())
        assertTrue(open.all { it.status == "new" })

        val search = repository.incidents(search = "Бассейн")
        assertTrue(search.isNotEmpty())
        assertTrue(search.all {
            it.zoneName.contains("Бассейн", ignoreCase = true) ||
                it.typeTitle.contains("Бассейн", ignoreCase = true) ||
                it.description.contains("Бассейн", ignoreCase = true)
        })

        val critical = repository.incidents(criticality = 3)
        assertTrue(critical.isNotEmpty())
        assertTrue(critical.all { it.criticality == 3 })

        val medium = repository.incidents(criticality = 2)
        assertTrue(medium.isNotEmpty())
        assertTrue(medium.all { it.criticality == 2 })
    }

    @Test
    fun `incident card contains events and details`() {
        val id = repository.incidents().first().id
        val details = repository.incident(id)
        assertNotNull(details)
        assertTrue(details!!.description.isNotBlank())
        assertTrue(repository.events(id).isNotEmpty())
    }

    @Test
    fun `create incident writes incident and history atomically`() {
        val before = repository.incidents().size
        val zone = repository.zones().first { it.status == "open" }
        val type = repository.incidentTypes().first()

        val id = repository.createIncident(
            zoneId = zone.id,
            typeId = type.id,
            equipmentId = null,
            criticality = 2,
            description = "Тестовое происшествие для проверки транзакции."
        )

        assertEquals(before + 1, repository.incidents().size)
        val created = repository.incident(id)
        assertEquals("new", created?.status)
        val events = repository.events(id)
        assertEquals(1, events.size)
        assertEquals("created", events.first().action)
    }

    @Test
    fun `status workflow new to in progress to resolved to closed`() {
        val id = repository.createIncident(
            zoneId = 1,
            typeId = 1,
            equipmentId = null,
            criticality = 1,
            description = "Проверка полного жизненного цикла происшествия."
        )
        repository.takeIncident(id)
        assertEquals("in_progress", repository.incident(id)?.status)

        repository.resolveIncident(id, "Помощь оказана, угроза устранена.")
        val resolved = repository.incident(id)
        assertEquals("resolved", resolved?.status)
        assertNotNull(resolved?.resolvedAt)

        repository.closeIncident(id)
        assertEquals("closed", repository.incident(id)?.status)
        assertEquals(4, repository.events(id).size)
    }

    @Test
    fun `invalid status transition is rejected`() {
        val id = repository.createIncident(
            zoneId = 1,
            typeId = 1,
            equipmentId = null,
            criticality = 1,
            description = "Проверка запрета перехода статуса."
        )
        try {
            repository.closeIncident(id)
            throw AssertionError("Закрытие нового происшествия должно быть запрещено")
        } catch (expected: DomainException) {
            assertTrue(expected.message!!.isNotBlank())
        }
        assertEquals("new", repository.incident(id)?.status)
    }

    @Test
    fun `zones are loaded with current load and cannot be deleted`() {
        val zones = repository.zones()
        assertEquals(8, zones.size)
        assertTrue(zones.all { it.capacity > 0 })

        val zoneWithHistory = zones.first { it.name.contains("Волна") }
        try {
            repository.deleteZone(zoneWithHistory.id)
            throw AssertionError("Удаление зоны с историей должно быть запрещено")
        } catch (expected: DomainException) {
            assertTrue(expected.message!!.contains("связаны", ignoreCase = true))
        }
    }

    @Test
    fun `add and update zone validates values`() {
        val id = repository.addZone("Тестовая лагуна", "pool", 33, 55.5)
        val created = repository.zones().first { it.id == id }
        assertEquals(33, created.capacity)

        repository.updateZone(id, "Тестовая лагуна 2", "spa", 44, 66.5, "maintenance")
        val updated = repository.zones().first { it.id == id }
        assertEquals("Тестовая лагуна 2", updated.name)
        assertEquals("spa", updated.zoneType)
        assertEquals(44, updated.capacity)
        assertEquals(66.5, updated.areaM2, 0.01)
        assertEquals("maintenance", updated.status)

        try {
            repository.updateZone(id, "Тестовая лагуна 2", "spa", 0, 66.5, "open")
            throw AssertionError("Нулевая вместимость должна быть отклонена")
        } catch (expected: DomainException) {
            assertTrue(expected.message!!.isNotBlank())
        }
    }

    @Test
    fun `shift overlap is rejected by database trigger`() {
        val staff = repository.staff().first { it.isActive }
        val zone = repository.zones().first()
        val date = LocalDate.now().plusDays(20)
        repository.addShift(staff.id, zone.id, date.atTime(8, 0), 8)

        try {
            repository.addShift(staff.id, zone.id, date.atTime(12, 0), 8)
            throw AssertionError("Пересечение смен должно быть отклонено")
        } catch (expected: DomainException) {
            assertTrue(expected.message!!.contains("пересек"))
        }
    }

    @Test
    fun `past shift cannot be deleted`() {
        val past = repository.shifts(
            LocalDateTime.of(2020, 1, 1, 0, 0).format(
                java.time.format.DateTimeFormatter.ofPattern("yyyy-MM-dd HH:mm:ss")
            ),
            LocalDateTime.now().format(
                java.time.format.DateTimeFormatter.ofPattern("yyyy-MM-dd HH:mm:ss")
            )
        )
        assertTrue(past.isNotEmpty())
        try {
            repository.deleteShift(past.first().id)
            throw AssertionError("Прошедшую смену удалять нельзя")
        } catch (expected: DomainException) {
            assertTrue(expected.message!!.contains("истории"))
        }
    }

    @Test
    fun `reports are built from database`() {
        val operational = repository.reportOperational(null)
        assertFalse(operational.rows.isEmpty())

        val operationalMedium = repository.reportOperational(2)
        assertTrue(operationalMedium.rows.isNotEmpty())
        assertTrue(operationalMedium.rows.all { it[4] == Formats.criticalityLabel(2) })

        val summary = repository.reportSummary(
            LocalDate.now().minusDays(29).atStartOfDay().format(
                java.time.format.DateTimeFormatter.ofPattern("yyyy-MM-dd HH:mm:ss")
            ),
            LocalDate.now().plusDays(1).atStartOfDay().format(
                java.time.format.DateTimeFormatter.ofPattern("yyyy-MM-dd HH:mm:ss")
            )
        )
        assertEquals(8, summary.rows.size)

        val problems = repository.reportProblems(60)
        assertFalse(problems.rows.isEmpty())
    }

    @Test
    fun `data persists after database manager reopen`() {
        val id = repository.createIncident(
            zoneId = 2,
            typeId = 2,
            equipmentId = null,
            criticality = 2,
            description = "Проверка сохранения данных между запусками приложения."
        )
        manager.close()

        val reopened = DatabaseManager(context)
        val reopenedRepository = WaterparkRepository(reopened)
        try {
            val incident = reopenedRepository.incident(id)
            assertNotNull(incident)
            assertEquals("new", incident?.status)
            assertTrue(reopenedRepository.events(id).isNotEmpty())
        } finally {
            reopened.close()
        }
    }

    @Test
    fun `CSV export writes BOM and report rows`() {
        val report = repository.reportOperational(null)
        val file = CsvExporter.export(context, report)
        assertTrue(file.exists())
        val text = file.readText(Charsets.UTF_8)
        assertTrue(text.startsWith("\uFEFF"))
        assertTrue(text.contains("Оперативный отчёт"))
        assertTrue(text.contains(report.rows.first().first()))
    }

    @Test
    fun `formats produce readable values`() {
        assertEquals("Новое", Formats.statusLabel("new"))
        assertEquals("В работе", Formats.statusLabel("in_progress"))
        assertEquals("2 ч 5 мин", Formats.durationText(125))
        assertEquals("45 мин", Formats.durationText(45))
        assertEquals("Высокая", Formats.criticalityLabel(3))
    }

    @Test
    fun `current admin and local incident age are computed from database`() {
        val admin = repository.currentAdmin()
        assertTrue(admin.fullName.contains("Смирнова", ignoreCase = true))

        val id = repository.createIncident(
            zoneId = 1,
            typeId = 1,
            equipmentId = null,
            criticality = 1,
            description = "Проверка локального времени происшествия."
        )
        val age = repository.incident(id)?.durationMinutes ?: 0
        assertTrue("Возраст не должен быть отрицательным: $age", age in 0..2)
    }

    @Test
    fun `staff and equipment can be added and edited`() {
        val staffId = repository.addStaff(
            fullName = "Тестовый Сотрудник Иван Иванович",
            positionId = repository.positions().first().id,
            phone = "+375299000001",
            hiredAt = "2026-01-10",
            isActive = true
        )
        repository.updateStaff(
            staffId,
            "Тестовый Сотрудник Иван Петрович",
            repository.positions().first().id,
            "+375299000001",
            "2026-01-10",
            false
        )
        val person = repository.staff().first { it.id == staffId }
        assertEquals("Тестовый Сотрудник Иван Петрович", person.fullName)
        assertFalse(person.isActive)

        val equipmentId = repository.addEquipment(
            code = "CAM-901",
            zoneId = 1,
            kind = "camera",
            installedAt = "2026-01-10",
            status = "active"
        )
        repository.updateEquipment(
            equipmentId, "CAM-901", 2, "sensor", "2026-01-11", "maintenance"
        )
        val item = repository.equipmentList().first { it.id == equipmentId }
        assertEquals(2L, item.zoneId)
        assertEquals("sensor", item.kind)
        assertEquals("maintenance", item.status)
    }

    @Test
    fun `database integrity is valid`() {
        val stats = repository.dbStats()
        assertEquals(3, stats.version)
        assertTrue(stats.incidents >= 64)
        val db = manager.database()
        val integrity = db.rawQuery("PRAGMA integrity_check", null).use {
            if (it.moveToFirst()) it.getString(0) else ""
        }
        assertEquals("ok", integrity)
    }
}
