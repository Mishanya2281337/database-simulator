package ru.waterpark.admin.util

import java.time.Duration
import java.time.LocalDate
import java.time.LocalDateTime
import java.time.format.DateTimeFormatter

object Formats {

    private val dbFormatter: DateTimeFormatter =
        DateTimeFormatter.ofPattern("yyyy-MM-dd HH:mm:ss")
    private val dbDateFormatter: DateTimeFormatter =
        DateTimeFormatter.ofPattern("yyyy-MM-dd")
    private val uiFormatter: DateTimeFormatter =
        DateTimeFormatter.ofPattern("dd.MM.yyyy HH:mm")
    private val uiDateFormatter: DateTimeFormatter =
        DateTimeFormatter.ofPattern("dd.MM.yyyy")
    private val timeFormatter: DateTimeFormatter =
        DateTimeFormatter.ofPattern("HH:mm")

    fun nowDb(): String = LocalDateTime.now().format(dbFormatter)

    fun todayDb(): String = LocalDate.now().format(dbDateFormatter)

    fun dbDate(date: LocalDate): String = date.format(dbDateFormatter)

    fun parseDb(value: String?): LocalDateTime? =
        value?.let { runCatching { LocalDateTime.parse(it, dbFormatter) }.getOrNull() }

    fun ui(value: String?): String =
        parseDb(value)?.format(uiFormatter) ?: (value ?: "—")

    fun uiTime(value: String?): String =
        parseDb(value)?.format(timeFormatter) ?: "—"

    fun uiDate(value: String?): String =
        parseDb(value)?.format(uiDateFormatter) ?: (value ?: "—")

    fun ageMinutes(value: String?): Long {
        val time = parseDb(value) ?: return 0
        return Duration.between(time, LocalDateTime.now()).toMinutes().coerceAtLeast(0)
    }

    fun durationText(minutes: Long): String {
        if (minutes < 60) return "$minutes мин"
        val hours = minutes / 60
        val rest = minutes % 60
        return if (rest == 0L) "$hours ч" else "$hours ч $rest мин"
    }

    fun statusLabel(status: String): String = when (status) {
        "new" -> "Новое"
        "in_progress" -> "В работе"
        "resolved" -> "Решено"
        "closed" -> "Закрыто"
        else -> status
    }

    fun criticalityLabel(value: Int): String = when (value) {
        1 -> "Низкая"
        2 -> "Средняя"
        3 -> "Высокая"
        else -> "—"
    }

    fun zoneTypeLabel(type: String): String = when (type) {
        "pool" -> "Бассейн"
        "slide" -> "Горка"
        "hall" -> "Холл / зона отдыха"
        "spa" -> "СПА"
        "kids" -> "Детская зона"
        else -> type
    }

    fun zoneStatusLabel(status: String): String = when (status) {
        "open" -> "Открыта"
        "closed" -> "Закрыта"
        "maintenance" -> "Обслуживание"
        else -> status
    }

    fun equipmentKindLabel(kind: String): String = when (kind) {
        "camera" -> "Камера"
        "pump" -> "Насос"
        "sensor" -> "Датчик"
        "lighting" -> "Освещение"
        else -> kind
    }

    fun actionLabel(action: String): String = when (action) {
        "created" -> "Зарегистрировано"
        "taken" -> "Взято в работу"
        "resolved" -> "Решение зафиксировано"
        "closed" -> "Закрыто"
        "reopened" -> "Возвращено в работу"
        "commented" -> "Комментарий"
        else -> action
    }

    fun plural(count: Long, one: String, few: String, many: String): String {
        val n = kotlin.math.abs(count) % 100
        val n1 = n % 10
        return when {
            n in 11..14 -> many
            n1 == 1L -> one
            n1 in 2..4 -> few
            else -> many
        }
    }

    fun shiftsCount(count: Int): String =
        "$count ${plural(count.toLong(), "смена", "смены", "смен")}"

    fun actionIcon(action: String): String = when (action) {
        "created" -> "＋"
        "taken" -> "▶"
        "resolved" -> "✓"
        "closed" -> "■"
        "reopened" -> "↺"
        else -> "•"
    }
}
