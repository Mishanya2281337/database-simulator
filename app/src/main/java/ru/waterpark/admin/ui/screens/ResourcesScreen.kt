package ru.waterpark.admin.ui.screens

import androidx.compose.foundation.clickable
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
import androidx.compose.material.icons.filled.Build
import androidx.compose.material.icons.filled.Groups
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.FloatingActionButton
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Scaffold
import androidx.compose.material3.SnackbarHost
import androidx.compose.material3.SnackbarHostState
import androidx.compose.material3.Switch
import androidx.compose.material3.Tab
import androidx.compose.material3.TabRow
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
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
import ru.waterpark.admin.data.Equipment
import ru.waterpark.admin.data.Position
import ru.waterpark.admin.data.Staff
import ru.waterpark.admin.data.Zone
import ru.waterpark.admin.ui.components.DropdownField
import ru.waterpark.admin.ui.components.EmptyState
import ru.waterpark.admin.ui.components.ErrorCard
import ru.waterpark.admin.ui.components.LoadingBox
import ru.waterpark.admin.ui.components.ScreenHeader
import ru.waterpark.admin.ui.components.TagBadge
import ru.waterpark.admin.ui.components.zoneStatusColor
import ru.waterpark.admin.util.Formats
import ru.waterpark.admin.vm.ResourcesViewModel
import java.time.LocalDate

@Composable
fun ResourcesScreen(
    onBack: () -> Unit,
    viewModel: ResourcesViewModel = viewModel()
) {
    val state by viewModel.state.collectAsState()
    val snackbar = remember { SnackbarHostState() }
    var tab by rememberSaveable { mutableStateOf(0) }
    var editStaffId by rememberSaveable { mutableStateOf<Long?>(null) }
    var editEquipmentId by rememberSaveable { mutableStateOf<Long?>(null) }
    var showStaffDialog by rememberSaveable { mutableStateOf(false) }
    var showEquipmentDialog by rememberSaveable { mutableStateOf(false) }
    var dialogError by rememberSaveable { mutableStateOf<String?>(null) }

    LaunchedEffect(state.message) {
        state.message?.let {
            snackbar.showSnackbar(it)
            viewModel.consumeMessage()
        }
    }

    Scaffold(
        containerColor = MaterialTheme.colorScheme.background,
        topBar = {
            ScreenHeader(
                title = "Сотрудники и оборудование",
                subtitle = "Сотрудников: ${state.staff.size} · оборудования: ${state.equipment.size}",
                onBack = onBack
            )
        },
        snackbarHost = { SnackbarHost(snackbar) },
        floatingActionButton = {
            FloatingActionButton(onClick = {
                dialogError = null
                if (tab == 0) showStaffDialog = true else showEquipmentDialog = true
            }) {
                Icon(
                    Icons.Default.Add,
                    contentDescription = if (tab == 0) "Добавить сотрудника" else "Добавить оборудование"
                )
            }
        }
    ) { padding ->
        Column(
            Modifier
                .fillMaxSize()
                .padding(padding)
        ) {
            TabRow(selectedTabIndex = tab) {
                Tab(selected = tab == 0, onClick = { tab = 0 }, text = { Text("Сотрудники") })
                Tab(selected = tab == 1, onClick = { tab = 1 }, text = { Text("Оборудование") })
            }
            when {
                state.error != null -> ErrorCard(state.error!!, onRetry = viewModel::refresh)
                state.loading -> LoadingBox()
                tab == 0 && state.staff.isEmpty() -> EmptyState(
                    Icons.Default.Groups, "Сотрудников нет",
                    "Добавьте первого сотрудника кнопкой ниже."
                )
                tab == 1 && state.equipment.isEmpty() -> EmptyState(
                    Icons.Default.Build, "Оборудования нет",
                    "Добавьте оборудование кнопкой ниже."
                )
                tab == 0 -> LazyColumn(contentPadding = PaddingValues(bottom = 96.dp)) {
                    items(state.staff, key = { it.id }) { person ->
                        Card(
                            Modifier
                                .fillMaxWidth()
                                .padding(horizontal = 16.dp, vertical = 4.dp)
                                .clickable {
                                    dialogError = null
                                    editStaffId = person.id
                                },
                            colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface)
                        ) {
                            Column(Modifier.padding(14.dp)) {
                                Row(
                                    Modifier.fillMaxWidth(),
                                    horizontalArrangement = Arrangement.SpaceBetween
                                ) {
                                    Text(
                                        person.fullName,
                                        style = MaterialTheme.typography.titleMedium,
                                        modifier = Modifier.weight(1f)
                                    )
                                    TagBadge(
                                        if (person.isActive) "Активен" else "Неактивен",
                                        if (person.isActive) MaterialTheme.colorScheme.primary
                                        else MaterialTheme.colorScheme.error
                                    )
                                }
                                Spacer(Modifier.height(4.dp))
                                Text(
                                    "${person.position} · ${person.phone} · принят ${person.hiredAt}",
                                    style = MaterialTheme.typography.bodyMedium,
                                    color = MaterialTheme.colorScheme.onSurfaceVariant
                                )
                            }
                        }
                    }
                }
                else -> LazyColumn(contentPadding = PaddingValues(bottom = 96.dp)) {
                    items(state.equipment, key = { it.id }) { item ->
                        Card(
                            Modifier
                                .fillMaxWidth()
                                .padding(horizontal = 16.dp, vertical = 4.dp)
                                .clickable {
                                    dialogError = null
                                    editEquipmentId = item.id
                                },
                            colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface)
                        ) {
                            Column(Modifier.padding(14.dp)) {
                                Row(
                                    Modifier.fillMaxWidth(),
                                    horizontalArrangement = Arrangement.SpaceBetween
                                ) {
                                    Text(
                                        item.code,
                                        style = MaterialTheme.typography.titleMedium,
                                        modifier = Modifier.weight(1f)
                                    )
                                    TagBadge(
                                        equipmentStatusLabel(item.status),
                                        equipmentStatusColor(item.status)
                                    )
                                }
                                Spacer(Modifier.height(4.dp))
                                Text(
                                    "${Formats.equipmentKindLabel(item.kind)} · ${item.zoneName} · " +
                                        "установлено ${item.installedAt}",
                                    style = MaterialTheme.typography.bodyMedium,
                                    color = MaterialTheme.colorScheme.onSurfaceVariant
                                )
                            }
                        }
                    }
                }
            }
        }
    }

    if (showStaffDialog || editStaffId != null) {
        val existing = state.staff.firstOrNull { it.id == editStaffId }
        StaffDialog(
            existing = existing,
            positions = state.positions,
            busy = state.busy,
            error = dialogError,
            onDismiss = {
                if (!state.busy) {
                    showStaffDialog = false
                    editStaffId = null
                    dialogError = null
                }
            },
            onSave = { fullName, positionId, phone, hiredAt, isActive ->
                val success: () -> Unit = {
                    showStaffDialog = false
                    editStaffId = null
                    dialogError = null
                }
                val failure: (String) -> Unit = { dialogError = it }
                if (existing == null) {
                    viewModel.addStaff(fullName, positionId, phone, hiredAt, isActive, success, failure)
                } else {
                    viewModel.updateStaff(existing.id, fullName, positionId, phone, hiredAt, isActive, success, failure)
                }
            }
        )
    }

    if (showEquipmentDialog || editEquipmentId != null) {
        val existing = state.equipment.firstOrNull { it.id == editEquipmentId }
        EquipmentDialog(
            existing = existing,
            zones = state.zones,
            busy = state.busy,
            error = dialogError,
            onDismiss = {
                if (!state.busy) {
                    showEquipmentDialog = false
                    editEquipmentId = null
                    dialogError = null
                }
            },
            onSave = { code, zoneId, kind, installedAt, status ->
                val success: () -> Unit = {
                    showEquipmentDialog = false
                    editEquipmentId = null
                    dialogError = null
                }
                val failure: (String) -> Unit = { dialogError = it }
                if (existing == null) {
                    viewModel.addEquipment(code, zoneId, kind, installedAt, status, success, failure)
                } else {
                    viewModel.updateEquipment(existing.id, code, zoneId, kind, installedAt, status, success, failure)
                }
            }
        )
    }
}

@Composable
private fun StaffDialog(
    existing: Staff?,
    positions: List<Position>,
    busy: Boolean,
    error: String?,
    onDismiss: () -> Unit,
    onSave: (String, Long, String, String, Boolean) -> Unit
) {
    var fullName by rememberSaveable(existing?.id) { mutableStateOf(existing?.fullName ?: "") }
    var positionId by rememberSaveable(existing?.id) {
        mutableStateOf(existing?.positionId ?: positions.firstOrNull()?.id ?: 0L)
    }
    var phone by rememberSaveable(existing?.id) { mutableStateOf(existing?.phone ?: "+375") }
    var hiredAt by rememberSaveable(existing?.id) {
        mutableStateOf(existing?.hiredAt ?: LocalDate.now().toString())
    }
    var active by rememberSaveable(existing?.id) { mutableStateOf(existing?.isActive ?: true) }

    val valid = fullName.trim().length in 5..120 &&
        positionId > 0 &&
        Regex("^\\+375\\d{9}$").matches(phone.trim()) &&
        runCatching { LocalDate.parse(hiredAt.trim()) }.isSuccess

    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text(if (existing == null) "Новый сотрудник" else "Сотрудник") },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                OutlinedTextField(
                    value = fullName,
                    onValueChange = { fullName = it.take(120) },
                    label = { Text("ФИО") },
                    singleLine = true,
                    isError = fullName.isNotEmpty() && fullName.trim().length !in 5..120
                )
                DropdownField(
                    label = "Должность",
                    options = positions.map { it.id to it.title },
                    selected = positionId.takeIf { it > 0 },
                    onSelect = { positionId = it ?: 0L }
                )
                OutlinedTextField(
                    value = phone,
                    onValueChange = { phone = it.take(13) },
                    label = { Text("Телефон (+375XXXXXXXXX)") },
                    singleLine = true,
                    isError = phone.length > 4 && !Regex("^\\+375\\d{9}$").matches(phone)
                )
                OutlinedTextField(
                    value = hiredAt,
                    onValueChange = { hiredAt = it.take(10) },
                    label = { Text("Дата приёма (ГГГГ-ММ-ДД)") },
                    singleLine = true,
                    isError = runCatching { LocalDate.parse(hiredAt) }.isFailure
                )
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Text("Активен", modifier = Modifier.weight(1f))
                    Switch(checked = active, onCheckedChange = { active = it })
                }
                if (error != null) {
                    Text(error, color = MaterialTheme.colorScheme.error)
                }
            }
        },
        confirmButton = {
            Button(
                enabled = valid && !busy,
                onClick = { onSave(fullName, positionId, phone, hiredAt, active) }
            ) { Text(if (busy) "Сохранение…" else "Сохранить") }
        },
        dismissButton = {
            TextButton(onClick = onDismiss, enabled = !busy) { Text("Отмена") }
        }
    )
}

@Composable
private fun EquipmentDialog(
    existing: Equipment?,
    zones: List<Zone>,
    busy: Boolean,
    error: String?,
    onDismiss: () -> Unit,
    onSave: (String, Long, String, String, String) -> Unit
) {
    var code by rememberSaveable(existing?.id) { mutableStateOf(existing?.code ?: "") }
    var zoneId by rememberSaveable(existing?.id) {
        mutableStateOf(existing?.zoneId ?: zones.firstOrNull()?.id ?: 0L)
    }
    var kind by rememberSaveable(existing?.id) { mutableStateOf(existing?.kind ?: "camera") }
    var installedAt by rememberSaveable(existing?.id) {
        mutableStateOf(existing?.installedAt ?: LocalDate.now().toString())
    }
    var status by rememberSaveable(existing?.id) { mutableStateOf(existing?.status ?: "active") }

    val valid = Regex("^(CAM|PMP|SNS|LGT)-\\d{3}$").matches(code.trim().uppercase()) &&
        zoneId > 0 &&
        runCatching { LocalDate.parse(installedAt.trim()) }.isSuccess

    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text(if (existing == null) "Новое оборудование" else "Оборудование") },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                OutlinedTextField(
                    value = code,
                    onValueChange = { code = it.uppercase().take(7) },
                    label = { Text("Код (CAM/PMP/SNS/LGT-001)") },
                    singleLine = true,
                    isError = code.isNotEmpty() &&
                        !Regex("^(CAM|PMP|SNS|LGT)-\\d{3}$").matches(code.trim().uppercase())
                )
                DropdownField(
                    label = "Зона",
                    options = zones.map { it.id to it.name },
                    selected = zoneId.takeIf { it > 0 },
                    onSelect = { zoneId = it ?: 0L }
                )
                DropdownField(
                    label = "Вид оборудования",
                    options = listOf(
                        "camera" to "Камера",
                        "pump" to "Насос",
                        "sensor" to "Датчик",
                        "lighting" to "Освещение"
                    ),
                    selected = kind,
                    onSelect = { kind = it ?: "camera" }
                )
                OutlinedTextField(
                    value = installedAt,
                    onValueChange = { installedAt = it.take(10) },
                    label = { Text("Дата установки (ГГГГ-ММ-ДД)") },
                    singleLine = true,
                    isError = runCatching { LocalDate.parse(installedAt) }.isFailure
                )
                DropdownField(
                    label = "Состояние",
                    options = listOf(
                        "active" to "Активно",
                        "faulty" to "Неисправно",
                        "maintenance" to "Обслуживание",
                        "retired" to "Списано"
                    ),
                    selected = status,
                    onSelect = { status = it ?: "active" }
                )
                if (error != null) {
                    Text(error, color = MaterialTheme.colorScheme.error)
                }
            }
        },
        confirmButton = {
            Button(
                enabled = valid && !busy,
                onClick = { onSave(code, zoneId, kind, installedAt, status) }
            ) { Text(if (busy) "Сохранение…" else "Сохранить") }
        },
        dismissButton = {
            TextButton(onClick = onDismiss, enabled = !busy) { Text("Отмена") }
        }
    )
}

private fun equipmentStatusLabel(status: String): String = when (status) {
    "active" -> "Активно"
    "faulty" -> "Неисправно"
    "maintenance" -> "Обслуживание"
    "retired" -> "Списано"
    else -> status
}

private fun equipmentStatusColor(status: String) = when (status) {
    "active" -> androidx.compose.ui.graphics.Color(0xFF2E7D32)
    "faulty" -> androidx.compose.ui.graphics.Color(0xFFC62828)
    "maintenance" -> androidx.compose.ui.graphics.Color(0xFFEF6C00)
    else -> androidx.compose.ui.graphics.Color(0xFF607D8B)
}
