package ru.waterpark.admin.ui.screens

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
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Add
import androidx.compose.material.icons.filled.ChevronLeft
import androidx.compose.material.icons.filled.ChevronRight
import androidx.compose.material.icons.filled.DeleteOutline
import androidx.compose.material.icons.filled.EventBusy
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.DatePicker
import androidx.compose.material3.DatePickerDialog
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.FilterChip
import androidx.compose.material3.FloatingActionButton
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Scaffold
import androidx.compose.material3.SnackbarHost
import androidx.compose.material3.SnackbarHostState
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.rememberDatePickerState
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.lifecycle.viewmodel.compose.viewModel
import ru.waterpark.admin.data.Shift
import ru.waterpark.admin.ui.components.DropdownField
import ru.waterpark.admin.ui.components.EmptyState
import ru.waterpark.admin.ui.components.ErrorCard
import ru.waterpark.admin.ui.components.LoadingBox
import ru.waterpark.admin.ui.components.ScreenHeader
import ru.waterpark.admin.util.Formats
import ru.waterpark.admin.vm.ShiftsViewModel
import java.time.Instant
import java.time.LocalDate
import java.time.LocalTime
import java.time.ZoneOffset
import java.time.format.DateTimeFormatter
import java.util.Locale

@Composable
fun ShiftsScreen(viewModel: ShiftsViewModel = viewModel()) {
    val state by viewModel.state.collectAsState()
    val snackbar = remember { SnackbarHostState() }
    var showAdd by remember { mutableStateOf(false) }

    LaunchedEffect(state.message) {
        state.message?.let {
            snackbar.showSnackbar(it)
            viewModel.consumeMessage()
        }
    }

    val rangeEnd = state.anchor.plusDays(ShiftsViewModel.WEEK_DAYS - 1)
    val rangeText = "${state.anchor.format(DAY_FMT)} — ${rangeEnd.format(DAY_FMT)}"

    Scaffold(
        containerColor = MaterialTheme.colorScheme.background,
        topBar = {
            ScreenHeader(
                title = "Смены сотрудников",
                subtitle = rangeText
            )
        },
        snackbarHost = { SnackbarHost(snackbar) },
        floatingActionButton = {
            FloatingActionButton(onClick = { showAdd = true }) {
                Icon(Icons.Default.Add, contentDescription = "Назначить смену")
            }
        }
    ) { padding ->
        Column(
            Modifier
                .fillMaxSize()
                .padding(padding)
        ) {
            Row(
                Modifier
                    .fillMaxWidth()
                    .padding(horizontal = 12.dp),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.SpaceBetween
            ) {
                IconButton(onClick = { viewModel.shiftWeek(-7) }) {
                    Icon(Icons.Default.ChevronLeft, contentDescription = "Предыдущая неделя")
                }
                TextButton(onClick = {
                    viewModel.shiftWeek(LocalDate.now().toEpochDay() - state.anchor.toEpochDay())
                }) { Text("Текущая неделя") }
                IconButton(onClick = { viewModel.shiftWeek(7) }) {
                    Icon(Icons.Default.ChevronRight, contentDescription = "Следующая неделя")
                }
            }

            when {
                state.error != null -> ErrorCard(state.error!!, onRetry = viewModel::refresh)
                state.loading -> LoadingBox()
                state.shifts.isEmpty() -> EmptyState(
                    Icons.Default.EventBusy,
                    "Смен нет",
                    "На выбранную неделю смены не назначены."
                )
                else -> {
                    val grouped = state.shifts.groupBy { it.startsAt.take(10) }
                    LazyColumn(contentPadding = PaddingValues(bottom = 96.dp)) {
                        grouped.forEach { (day, shifts) ->
                            item(key = "day-$day") { DayHeader(day, shifts.size) }
                            items(shifts, key = { it.id }) { shift ->
                                ShiftCard(
                                    shift = shift,
                                    onDelete = { viewModel.deleteShift(shift.id) }
                                )
                            }
                        }
                    }
                }
            }
        }
    }

    if (showAdd) {
        AddShiftDialog(
            staff = state.staff.filter { it.isActive },
            zones = state.zones,
            onDismiss = { showAdd = false },
            onSave = { staffId, zoneId, date, time, hours ->
                viewModel.addShift(staffId, zoneId, date, time, hours)
                showAdd = false
            }
        )
    }
}

@Composable
private fun DayHeader(day: String, count: Int) {
    val date = runCatching { LocalDate.parse(day) }.getOrNull()
    val text = date?.format(
        DateTimeFormatter.ofPattern("d MMMM, EEEE", Locale("ru"))
    ) ?: day
    Row(
        Modifier
            .fillMaxWidth()
            .padding(start = 20.dp, end = 20.dp, top = 16.dp, bottom = 6.dp),
        horizontalArrangement = Arrangement.SpaceBetween
    ) {
        Text(
            text.replaceFirstChar { it.uppercase() },
            style = MaterialTheme.typography.titleMedium,
            color = MaterialTheme.colorScheme.primary
        )
        Text(
            "$count смен",
            style = MaterialTheme.typography.labelMedium,
            color = MaterialTheme.colorScheme.onSurfaceVariant
        )
    }
}

@Composable
private fun ShiftCard(shift: Shift, onDelete: () -> Unit) {
    val isPast = Formats.parseDb(shift.endsAt)?.isBefore(java.time.LocalDateTime.now()) == true
    Card(
        Modifier
            .fillMaxWidth()
            .padding(horizontal = 16.dp, vertical = 3.dp),
        colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface)
    ) {
        Row(
            Modifier
                .fillMaxWidth()
                .padding(14.dp),
            verticalAlignment = Alignment.CenterVertically
        ) {
            Column(
                Modifier.width(74.dp),
                horizontalAlignment = Alignment.CenterHorizontally
            ) {
                Text(
                    Formats.uiTime(shift.startsAt),
                    style = MaterialTheme.typography.titleMedium,
                    fontWeight = FontWeight.Bold
                )
                Text(
                    Formats.uiTime(shift.endsAt),
                    style = MaterialTheme.typography.labelMedium,
                    color = MaterialTheme.colorScheme.onSurfaceVariant
                )
            }
            Spacer(Modifier.width(10.dp))
            Column(Modifier.weight(1f)) {
                Text(shift.staffName, style = MaterialTheme.typography.titleMedium)
                Text(
                    shift.position,
                    style = MaterialTheme.typography.bodyMedium,
                    color = MaterialTheme.colorScheme.primary
                )
                Text(
                    shift.zoneName + if (isPast) " · прошедшая" else "",
                    style = MaterialTheme.typography.bodyMedium,
                    color = MaterialTheme.colorScheme.onSurfaceVariant
                )
            }
            IconButton(onClick = onDelete) {
                Icon(
                    Icons.Default.DeleteOutline,
                    contentDescription = "Отменить смену",
                    tint = if (isPast) {
                        MaterialTheme.colorScheme.outline
                    } else {
                        MaterialTheme.colorScheme.error
                    }
                )
            }
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun AddShiftDialog(
    staff: List<ru.waterpark.admin.data.Staff>,
    zones: List<ru.waterpark.admin.data.Zone>,
    onDismiss: () -> Unit,
    onSave: (Long, Long, LocalDate, LocalTime, Int) -> Unit
) {
    var staffId by remember { mutableStateOf<Long?>(null) }
    var zoneId by remember { mutableStateOf<Long?>(null) }
    var date by remember { mutableStateOf(LocalDate.now()) }
    var time by remember { mutableStateOf(LocalTime.of(8, 0)) }
    var hours by remember { mutableStateOf(8) }
    var showDatePicker by remember { mutableStateOf(false) }

    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text("Назначить смену") },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                DropdownField(
                    label = "Сотрудник",
                    options = staff.map { it.id to "${it.fullName} · ${it.position}" },
                    selected = staffId,
                    onSelect = { staffId = it }
                )
                DropdownField(
                    label = "Зона",
                    options = zones.map { it.id to it.name },
                    selected = zoneId,
                    onSelect = { zoneId = it }
                )
                OutlinedDateField(
                    label = "Дата смены",
                    date = date,
                    onClick = { showDatePicker = true }
                )
                Text("Начало смены", style = MaterialTheme.typography.labelLarge)
                Row(
                    Modifier
                        .fillMaxWidth()
                        .horizontalScroll(rememberScrollState()),
                    horizontalArrangement = Arrangement.spacedBy(6.dp)
                ) {
                    listOf(8, 9, 10, 12, 14, 16, 18).forEach { hour ->
                        FilterChip(
                            selected = time.hour == hour,
                            onClick = { time = LocalTime.of(hour, 0) },
                            label = { Text("%02d:00".format(hour)) }
                        )
                    }
                }
                Text("Длительность", style = MaterialTheme.typography.labelLarge)
                Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                    listOf(4, 8, 9, 12).forEach { value ->
                        FilterChip(
                            selected = hours == value,
                            onClick = { hours = value },
                            label = { Text("$value ч") }
                        )
                    }
                }
                Text(
                    "Смена: ${date.format(DAY_FMT)} · ${time}–${ShiftsViewModel.shiftEnd(time, hours)}",
                    style = MaterialTheme.typography.bodyMedium,
                    color = MaterialTheme.colorScheme.primary,
                    fontWeight = FontWeight.SemiBold
                )
            }
        },
        confirmButton = {
            Button(
                onClick = { onSave(staffId!!, zoneId!!, date, time, hours) },
                enabled = staffId != null && zoneId != null
            ) { Text("Назначить") }
        },
        dismissButton = {
            TextButton(onClick = onDismiss) { Text("Отмена") }
        }
    )

    if (showDatePicker) {
        val pickerState = rememberDatePickerState(
            initialSelectedDateMillis = date.atStartOfDay(ZoneOffset.UTC)
                .toInstant().toEpochMilli()
        )
        DatePickerDialog(
            onDismissRequest = { showDatePicker = false },
            confirmButton = {
                TextButton(onClick = {
                    pickerState.selectedDateMillis?.let { millis ->
                        date = Instant.ofEpochMilli(millis)
                            .atZone(ZoneOffset.UTC)
                            .toLocalDate()
                    }
                    showDatePicker = false
                }) { Text("Выбрать") }
            },
            dismissButton = {
                TextButton(onClick = { showDatePicker = false }) { Text("Отмена") }
            }
        ) {
            DatePicker(state = pickerState)
        }
    }
}

@Composable
private fun OutlinedDateField(label: String, date: LocalDate, onClick: () -> Unit) {
    Card(
        onClick = onClick,
        colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
        modifier = Modifier.fillMaxWidth()
    ) {
        Column(
            Modifier
                .fillMaxWidth()
                .padding(horizontal = 14.dp, vertical = 10.dp)
        ) {
            Text(
                label,
                style = MaterialTheme.typography.labelMedium,
                color = MaterialTheme.colorScheme.onSurfaceVariant
            )
            Text(date.format(DAY_FMT), style = MaterialTheme.typography.bodyLarge)
        }
    }
}

private val DAY_FMT = DateTimeFormatter.ofPattern("dd.MM.yyyy")
