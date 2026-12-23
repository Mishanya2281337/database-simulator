package ru.waterpark.admin.data

/** Строка списка происшествий. */
data class IncidentSummary(
    val id: Long,
    val openedAt: String,
    val status: String,
    val criticality: Int,
    val zoneName: String,
    val typeTitle: String,
    val description: String,
    val durationMinutes: Long,
    val eventsCount: Int
)

/** Полная карточка происшествия. */
data class IncidentDetails(
    val id: Long,
    val zoneId: Long,
    val zoneName: String,
    val typeId: Long,
    val typeTitle: String,
    val equipmentCode: String?,
    val criticality: Int,
    val status: String,
    val description: String,
    val reportedByName: String,
    val openedAt: String,
    val resolvedAt: String?,
    val resolution: String?,
    val durationMinutes: Long
)

data class IncidentEvent(
    val id: Long,
    val action: String,
    val staffName: String,
    val comment: String?,
    val createdAt: String
)

data class IncidentType(
    val id: Long,
    val code: String,
    val title: String,
    val defaultCriticality: Int
)

data class Zone(
    val id: Long,
    val name: String,
    val zoneType: String,
    val capacity: Int,
    val areaM2: Double,
    val status: String,
    val visitors: Int,
    val loadPercent: Double
)

data class Equipment(
    val id: Long,
    val code: String,
    val kind: String,
    val zoneId: Long,
    val zoneName: String = "",
    val installedAt: String = "",
    val status: String = "active"
)

data class Position(
    val id: Long,
    val title: String
)

data class Staff(
    val id: Long,
    val fullName: String,
    val position: String,
    val isActive: Boolean,
    val positionId: Long = 0,
    val phone: String = "",
    val hiredAt: String = ""
)

data class Shift(
    val id: Long,
    val staffName: String,
    val position: String,
    val zoneName: String,
    val startsAt: String,
    val endsAt: String,
    val note: String?
)

data class DashboardStats(
    val openIncidents: Int,
    val criticalIncidents: Int,
    val overloadedZones: Int,
    val overdueEquipment: Int,
    val todayIncidents: Int,
    val activeStaff: Int
)

data class ReportData(
    val title: String,
    val subtitle: String,
    val headers: List<String>,
    val rows: List<List<String>>
) {
    val isEmpty: Boolean get() = rows.isEmpty()
}

data class DbStats(
    val path: String,
    val sizeKb: Long,
    val version: Int,
    val tables: List<Pair<String, Int>>,
    val incidents: Int,
    val events: Int
)

/** Ошибка предметной области с понятным пользователю сообщением. */
class DomainException(message: String) : Exception(message)

/** Безопасное сообщение для пользователя: технические исключения не показываем. */
fun Throwable.userMessage(fallback: String): String =
    (this as? DomainException)?.message?.takeIf { it.isNotBlank() } ?: fallback
