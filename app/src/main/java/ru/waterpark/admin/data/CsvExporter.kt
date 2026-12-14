package ru.waterpark.admin.data

import android.content.Context
import android.content.Intent
import androidx.core.content.FileProvider
import ru.waterpark.admin.BuildConfig
import java.io.File
import java.time.LocalDateTime
import java.time.format.DateTimeFormatter

/**
 * Выгрузка отчёта в CSV.
 *
 * Файл формируется в кэше приложения и передаётся другим приложениям через
 * FileProvider. Кодировка UTF-8 с BOM, разделитель «;» — так Excel корректно
 * открывает русскоязычные данные.
 */
object CsvExporter {

    fun export(context: Context, report: ReportData): File {
        val dir = File(context.cacheDir, "exports").apply { mkdirs() }
        val stamp = LocalDateTime.now().format(DateTimeFormatter.ofPattern("yyyyMMdd_HHmmss"))
        val file = File(dir, "report_${stamp}.csv")

        val builder = StringBuilder()
        builder.append('\uFEFF')
        builder.append("Отчёт;").append(report.title).append("\r\n")
        builder.append("Период/условия;").append(report.subtitle).append("\r\n")
        builder.append("Сформировано;")
            .append(LocalDateTime.now().format(DateTimeFormatter.ofPattern("dd.MM.yyyy HH:mm")))
            .append("\r\n\r\n")
        builder.append(report.headers.joinToString(";") { escape(it) }).append("\r\n")
        report.rows.forEach { row ->
            builder.append(row.joinToString(";") { escape(it) }).append("\r\n")
        }
        file.writeText(builder.toString(), Charsets.UTF_8)
        return file
    }

    fun share(context: Context, file: File) {
        val uri = FileProvider.getUriForFile(
            context,
            "${BuildConfig.APPLICATION_ID}.fileprovider",
            file
        )
        val intent = Intent(Intent.ACTION_SEND).apply {
            type = "text/csv"
            putExtra(Intent.EXTRA_STREAM, uri)
            putExtra(Intent.EXTRA_SUBJECT, file.name)
            addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
        }
        context.startActivity(Intent.createChooser(intent, "Отправить отчёт"))
    }

    private fun escape(value: String): String {
        if (value.contains(';') || value.contains('"') || value.contains('\n')) {
            return "\"" + value.replace("\"", "\"\"") + "\""
        }
        return value
    }
}
