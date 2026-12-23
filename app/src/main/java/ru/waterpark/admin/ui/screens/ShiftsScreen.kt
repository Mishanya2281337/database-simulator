package ru.waterpark.admin.ui.screens

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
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
import androidx.compose.material3.FloatingActionButton
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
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
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.lifecycle.viewmodel.compose.viewModel
import ru.waterpark.admin.data.Shift
import ru.waterpark.admin.ui.components.ConfirmDialog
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
    var showAdd by rememberSaveable { mutableStateOf(false) }
    var deleteTargetId by rememberSaveable { mutableStateOf<Long?>(null) }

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
            FloatingActionButton(onClick = {
                viewModel.clearSaveError()
                showAdd = true
            }) {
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
                                    onDelete = { deleteTargetId = shift.id }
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
            busy = state.busy,
            error = state.saveError,
            onDismiss = {
                if (!state.busy) {
                    showAdd = false
                    viewModel.clearSaveError()
                }
            },
            onSave = { staffId, zoneId, date, time, hours ->
                viewModel.addShift(staffId, zoneId, date, time, hours) {
                    showAdd = false
                }
            }
        )
    }

    deleteTargetId?.let { id ->
        val shift = state.shifts.firstOrNull { it.id == id }
        ConfirmDialog(
            title = "Отменить смену?",
            text = if (shift != null) {
                "${shift.staffName} · ${Formats.ui(shift.startsAt)} — ${Formats.uiTime(shift.endsAt)}. " +
                    "Прошедшие смены удалить нельзя."
            } else {
                "Смена будет удалена."
            },
            confirmText = "Отменить смену",
            destructive = true,
            onConfirm = {
                if (id != null) viewModel.deleteShift(id)
                deleteTargetId = null
            },
            onDismiss = { deleteTargetId = null }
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
            Formats.shiftsCount(count),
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
    busy: Boolean,
    error: String?,
    onDismiss: () -> Unit,
    onSave: (Long, Long, LocalDate, LocalTime, Int) -> Unit
) {
    var staffId by rememberSaveable { mutableStateOf(0L) }
    var zoneId by rememberSaveable { mutableStateOf(0L) }
    var dateEpochDay by rememberSaveable { mutableStateOf(LocalDate.now().toEpochDay()) }
    var startText by rememberSaveable { mutableStateOf("08:00") }
    var hoursText by rememberSaveable { mutableStateOf("8") }
    var showDatePicker by rememberSaveable { mutableStateOf(false) }

    val date = LocalDate.ofEpochDay(dateEpochDay)
    val startTime = runCatching { LocalTime.parse(startText.trim(), HH_MM) }.getOrNull()
    val hours = hoursText.trim().toIntOrNull()?.takeIf { it in 1..12 }
    val valid = staffId > 0 && zoneId > 0 && startTime != null && hours != null

    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text("Назначить смену") },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                DropdownField(
                    label = "Сотрудник",
                    options = staff.map { it.id to "${it.fullName} · ${it.position}" },
                    selected = staffId.takeIf { it > 0 },
                    onSelect = { staffId = it ?: 0L }
                )
                DropdownField(
                    label = "Зона",
                    options = zones.map { it.id to it.name },
                    selected = zoneId.takeIf { it > 0 },
                    onSelect = { zoneId = it ?: 0L }
                )
                OutlinedDateField(
                    label = "Дата смены",
                    date = date,
                    onClick = { showDatePicker = true }
                )
                OutlinedTextField(
                    value = startText,
                    onValueChange = { startText = it.take(5) },
                    label = { Text("Начало смены (ЧЧ:ММ)") },
                    placeholder = { Text("08:00") },
                    singleLine = true,
                    isError = startText.isNotEmpty() && startTime == null,
                    supportingText = {
                        if (startTime == null) Text("Введите время в формате ЧЧ:ММ")
                    },
                    modifier = Modifier.fillMaxWidth()
                )
                OutlinedTextField(
                    value = hoursText,
                    onValueChange = { value ->
                        if (value.length <= 2 && value.all(Char::isDigit)) hoursText = value
                    },
                    label = { Text("Длительность, ч (1–12)") },
                    singleLine = true,
                    isError = hoursText.isNotEmpty() && hours == null,
                    supportingText = {
                        if (hours == null) Text("Допустимо от 1 до 12 часов")
                    },
                    modifier = Modifier.fillMaxWidth()
                )
                if (startTime != null && hours != null) {
                    Text(
                        "Смена: ${date.format(DAY_FMT)} · ${startTime.format(HH_MM)}–" +
                            ShiftsViewModel.shiftEnd(startTime, hours),
                        style = MaterialTheme.typography.bodyMedium,
                        color = MaterialTheme.colorScheme.primary,
                        fontWeight = FontWeight.SemiBold
                    )
                }
                if (error != null) {
                    Text(
                        error,
                        style = MaterialTheme.typography.bodyMedium,
                        color = MaterialTheme.colorScheme.error
                    )
                }
            }
        },
        confirmButton = {
            Button(
                onClick = {
                    if (valid && startTime != null && hours != null) {
                        onSave(staffId, zoneId, date, startTime, hours)
                    }
                },
                enabled = valid && !busy
            ) { Text(if (busy) "Сохранение…" else "Назначить") }
        },
        dismissButton = {
            TextButton(onClick = onDismiss, enabled = !busy) { Text("Отмена") }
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
                        dateEpochDay = Instant.ofEpochMilli(millis)
                            .atZone(ZoneOffset.UTC)
                            .toLocalDate()
                            .toEpochDay()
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
private val HH_MM = DateTimeFormatter.ofPattern("HH:mm")
