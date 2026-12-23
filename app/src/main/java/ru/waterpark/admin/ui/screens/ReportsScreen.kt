package ru.waterpark.admin.ui.screens

import android.content.Context
import androidx.compose.foundation.clickable
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.rememberScrollState
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.DateRange
import androidx.compose.material.icons.filled.FileDownload
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.DatePicker
import androidx.compose.material3.DatePickerDialog
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.FilterChip
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Scaffold
import androidx.compose.material3.SnackbarHost
import androidx.compose.material3.SnackbarHostState
import androidx.compose.material3.Tab
import androidx.compose.material3.TabRow
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.rememberDatePickerState
import androidx.compose.runtime.Composable
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import androidx.lifecycle.viewmodel.compose.viewModel
import kotlinx.coroutines.launch
import ru.waterpark.admin.data.CsvExporter
import ru.waterpark.admin.data.ReportData
import ru.waterpark.admin.data.userMessage
import ru.waterpark.admin.ui.components.ErrorCard
import ru.waterpark.admin.ui.components.LoadingBox
import ru.waterpark.admin.ui.components.ReportView
import ru.waterpark.admin.ui.components.ScreenHeader
import ru.waterpark.admin.util.Formats
import ru.waterpark.admin.vm.ReportTab
import ru.waterpark.admin.vm.ReportsViewModel
import java.time.Instant
import java.time.LocalDate
import java.time.ZoneOffset
import java.time.format.DateTimeFormatter

@Composable
fun ReportsScreen(viewModel: ReportsViewModel = viewModel()) {
    val state by viewModel.state.collectAsState()
    val context = LocalContext.current
    val snackbar = remember { SnackbarHostState() }
    val scope = rememberCoroutineScope()
    val exportAndShare: (ReportData) -> Unit = { report ->
        try {
            val file = CsvExporter.export(context, report)
            CsvExporter.share(context, file)
            scope.launch { snackbar.showSnackbar("CSV сформирован: ${file.name}") }
        } catch (e: Exception) {
            val message = e.userMessage("Нет приложения для отправки файла или не удалось создать CSV.")
            scope.launch { snackbar.showSnackbar("Не удалось выгрузить CSV: $message") }
        }
    }

    Scaffold(
        containerColor = MaterialTheme.colorScheme.background,
        topBar = {
            ScreenHeader(
                title = "Отчёты",
                subtitle = state.report?.title ?: "Формирование по данным БД",
                actions = {
                    IconButton(
                        onClick = {
                            state.report?.let(exportAndShare)
                        },
                        enabled = state.report != null
                    ) {
                        Icon(Icons.Default.FileDownload, contentDescription = "Выгрузить CSV")
                    }
                }
            )
        },
        snackbarHost = { SnackbarHost(snackbar) }
    ) { padding ->
        Column(
            Modifier
                .fillMaxSize()
                .padding(padding)
        ) {
            TabRow(selectedTabIndex = state.tab.ordinal) {
                ReportTab.entries.forEach { tab ->
                    Tab(
                        selected = state.tab == tab,
                        onClick = { viewModel.selectTab(tab) },
                        text = { Text(tab.title) }
                    )
                }
            }

            LazyColumn(
                contentPadding = PaddingValues(top = 8.dp, bottom = 24.dp),
                modifier = Modifier.fillMaxSize()
            ) {
                item {
                    when (state.tab) {
                        ReportTab.OPERATIONAL -> OperationalParams(state, viewModel)
                        ReportTab.SUMMARY -> SummaryParams(state, viewModel)
                        ReportTab.PROBLEMS -> ProblemParams(state, viewModel)
                    }
                }

                if (state.error != null) {
                    item { ErrorCard(state.error!!, onRetry = viewModel::generate) }
                }

                if (state.loading) {
                    item { LoadingBox() }
                } else {
                    state.report?.let { report ->
                        item { ReportView(report) }
                    }
                    state.extraReports.forEachIndexed { index, extra ->
                        item(key = "extra-$index") {
                            Spacer(Modifier.height(14.dp))
                            ReportView(extra)
                        }
                    }
                }

                item {
                    Row(
                        Modifier
                            .fillMaxWidth()
                            .padding(horizontal = 16.dp, vertical = 8.dp),
                        horizontalArrangement = Arrangement.spacedBy(8.dp)
                    ) {
                        Button(
                            onClick = viewModel::generate,
                            modifier = Modifier.weight(1f)
                        ) { Text("Сформировать") }
                        Button(
                            onClick = {
                                state.report?.let(exportAndShare)
                            },
                            enabled = state.report != null,
                            modifier = Modifier.weight(1f)
                        ) {
                            Icon(Icons.Default.FileDownload, contentDescription = null)
                            Spacer(Modifier.width(4.dp))
                            Text("CSV")
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun OperationalParams(
    state: ru.waterpark.admin.vm.ReportsUiState,
    viewModel: ReportsViewModel
) {
    Column(Modifier.padding(horizontal = 16.dp, vertical = 6.dp)) {
        Text(
            "Незавершённые происшествия (статусы «Новое» и «В работе»). " +
                "Фильтр по критичности: показываются только происшествия выбранного уровня. " +
                "Сортировка: критичность, затем время открытия.",
            style = MaterialTheme.typography.bodyMedium,
            color = MaterialTheme.colorScheme.onSurfaceVariant
        )
        Spacer(Modifier.height(8.dp))
        Row(
            Modifier
                .fillMaxWidth()
                .horizontalScroll(rememberScrollState()),
            horizontalArrangement = Arrangement.spacedBy(8.dp)
        ) {
            listOf(
                null to "Любая",
                1 to "Низкая",
                2 to "Средняя",
                3 to "Высокая"
            ).forEach { (value, label) ->
                FilterChip(
                    selected = state.criticality == value,
                    onClick = { viewModel.setCriticality(value) },
                    label = { Text(label) }
                )
            }
        }
    }
}

@Composable
private fun SummaryParams(
    state: ru.waterpark.admin.vm.ReportsUiState,
    viewModel: ReportsViewModel
) {
    var fromEpoch by rememberSaveable { mutableStateOf(state.from.toEpochDay()) }
    var toEpoch by rememberSaveable { mutableStateOf(state.to.toEpochDay()) }
    val from = LocalDate.ofEpochDay(fromEpoch)
    val to = LocalDate.ofEpochDay(toEpoch)

    Column(Modifier.padding(horizontal = 16.dp, vertical = 6.dp)) {
        Text(
            "Итоги по зонам: количество происшествий, завершённые и открытые, " +
                "среднее время решения, пик посещаемости.",
            style = MaterialTheme.typography.bodyMedium,
            color = MaterialTheme.colorScheme.onSurfaceVariant
        )
        Spacer(Modifier.height(8.dp))
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            DateField("Начало", from, Modifier.weight(1f)) { fromEpoch = it.toEpochDay() }
            DateField("Конец", to, Modifier.weight(1f)) { toEpoch = it.toEpochDay() }
        }
        Spacer(Modifier.height(8.dp))
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            TextButton(onClick = {
                val today = LocalDate.now()
                fromEpoch = today.minusDays(6).toEpochDay()
                toEpoch = today.toEpochDay()
                viewModel.setPeriod(today.minusDays(6), today)
            }) { Text("7 дней") }
            TextButton(onClick = {
                val today = LocalDate.now()
                fromEpoch = today.minusDays(29).toEpochDay()
                toEpoch = today.toEpochDay()
                viewModel.setPeriod(today.minusDays(29), today)
            }) { Text("30 дней") }
            TextButton(onClick = {
                val today = LocalDate.now()
                fromEpoch = today.minusDays(89).toEpochDay()
                toEpoch = today.toEpochDay()
                viewModel.setPeriod(today.minusDays(89), today)
            }) { Text("90 дней") }
        }
        Text(
            "Период: ${Formats.uiDate(Formats.dbDate(from))} — ${Formats.uiDate(Formats.dbDate(to))}",
            style = MaterialTheme.typography.labelMedium,
            color = MaterialTheme.colorScheme.onSurfaceVariant
        )
        val periodMessage = if (from > to) {
            "Дата начала не может быть позже даты окончания."
        } else {
            state.periodError
        }
        if (periodMessage != null) {
            Text(
                periodMessage,
                style = MaterialTheme.typography.labelMedium,
                color = MaterialTheme.colorScheme.error,
                modifier = Modifier.padding(top = 4.dp)
            )
        }
        if (from <= to && (from != state.from || to != state.to)) {
            Button(
                onClick = { viewModel.setPeriod(from, to) },
                modifier = Modifier.padding(top = 6.dp)
            ) { Text("Применить период") }
        }
    }
}

@Composable
private fun ProblemParams(
    state: ru.waterpark.admin.vm.ReportsUiState,
    viewModel: ReportsViewModel
) {
    Column(Modifier.padding(horizontal = 16.dp, vertical = 6.dp)) {
        Text(
            "Проблемы: перегрузка зон, открытые происшествия старше порога, " +
                "проверки оборудования старше 30 дней.",
            style = MaterialTheme.typography.bodyMedium,
            color = MaterialTheme.colorScheme.onSurfaceVariant
        )
        Spacer(Modifier.height(8.dp))
        Text("Порог просрочки происшествия", style = MaterialTheme.typography.labelLarge)
        Row(
            Modifier
                .fillMaxWidth()
                .horizontalScroll(rememberScrollState()),
            horizontalArrangement = Arrangement.spacedBy(8.dp)
        ) {
            listOf(60, 120, 240, 480).forEach { value ->
                FilterChip(
                    selected = state.thresholdMinutes == value,
                    onClick = {
                        viewModel.setThreshold(value)
                        viewModel.generate()
                    },
                    label = { Text("$value мин") }
                )
            }
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun DateField(
    label: String,
    date: LocalDate,
    modifier: Modifier = Modifier,
    onSelect: (LocalDate) -> Unit
) {
    var show by rememberSaveable { mutableStateOf(false) }

    Card(
        modifier = modifier.clickable { show = true },
        colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface)
    ) {
        Column(Modifier.padding(horizontal = 12.dp, vertical = 9.dp)) {
            Text(
                label,
                style = MaterialTheme.typography.labelMedium,
                color = MaterialTheme.colorScheme.onSurfaceVariant
            )
            Row(verticalAlignment = Alignment.CenterVertically) {
                Icon(
                    Icons.Default.DateRange,
                    contentDescription = null,
                    modifier = Modifier.size(16.dp),
                    tint = MaterialTheme.colorScheme.primary
                )
                Spacer(Modifier.width(4.dp))
                Text(date.format(DateTimeFormatter.ofPattern("dd.MM.yyyy")))
            }
        }
    }

    if (show) {
        val pickerState = rememberDatePickerState(
            initialSelectedDateMillis = date.atStartOfDay(ZoneOffset.UTC)
                .toInstant().toEpochMilli()
        )
        DatePickerDialog(
            onDismissRequest = { show = false },
            confirmButton = {
                TextButton(onClick = {
                    pickerState.selectedDateMillis?.let {
                        onSelect(
                            Instant.ofEpochMilli(it).atZone(ZoneOffset.UTC).toLocalDate()
                        )
                    }
                    show = false
                }) { Text("Выбрать") }
            },
            dismissButton = {
                TextButton(onClick = { show = false }) { Text("Отмена") }
            }
        ) { DatePicker(state = pickerState) }
    }
}
