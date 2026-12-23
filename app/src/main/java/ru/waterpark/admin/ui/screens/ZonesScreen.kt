package ru.waterpark.admin.ui.screens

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
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Add
import androidx.compose.material.icons.filled.Close
import androidx.compose.material.icons.filled.Delete
import androidx.compose.material.icons.filled.Pool
import androidx.compose.material.icons.filled.Search
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.FilterChip
import androidx.compose.material3.FloatingActionButton
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Scaffold
import androidx.compose.material3.SnackbarHost
import androidx.compose.material3.SnackbarHostState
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
import ru.waterpark.admin.data.Zone
import ru.waterpark.admin.ui.components.ConfirmDialog
import ru.waterpark.admin.ui.components.DropdownField
import ru.waterpark.admin.ui.components.EmptyState
import ru.waterpark.admin.ui.components.ErrorCard
import ru.waterpark.admin.ui.components.LoadingBox
import ru.waterpark.admin.ui.components.ScreenHeader
import ru.waterpark.admin.ui.components.TagBadge
import ru.waterpark.admin.ui.components.zoneStatusColor
import ru.waterpark.admin.ui.theme.Danger
import ru.waterpark.admin.ui.theme.Success
import ru.waterpark.admin.ui.theme.Warning
import ru.waterpark.admin.util.Formats
import ru.waterpark.admin.vm.ZonesViewModel

@Composable
fun ZonesScreen(viewModel: ZonesViewModel = viewModel()) {
    val state by viewModel.state.collectAsState()
    val snackbar = remember { SnackbarHostState() }
    var editZoneId by rememberSaveable { mutableStateOf<Long?>(null) }
    var showAdd by rememberSaveable { mutableStateOf(false) }
    val editZone = state.zones.firstOrNull { it.id == editZoneId }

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
                title = "Зоны аквапарка",
                subtitle = "Всего зон: ${state.zones.size}"
            )
        },
        snackbarHost = { SnackbarHost(snackbar) },
        floatingActionButton = {
            FloatingActionButton(onClick = { showAdd = true }) {
                Icon(Icons.Default.Add, contentDescription = "Добавить зону")
            }
        }
    ) { padding ->
        Column(
            Modifier
                .fillMaxSize()
                .padding(padding)
        ) {
            OutlinedTextField(
                value = state.search,
                onValueChange = viewModel::setSearch,
                modifier = Modifier
                    .fillMaxWidth()
                    .padding(horizontal = 16.dp, vertical = 4.dp),
                placeholder = { Text("Поиск зоны по названию") },
                leadingIcon = { Icon(Icons.Default.Search, contentDescription = null) },
                singleLine = true
            )
            Row(
                Modifier
                    .fillMaxWidth()
                    .horizontalScroll(rememberScrollState())
                    .padding(horizontal = 16.dp),
                horizontalArrangement = Arrangement.spacedBy(8.dp)
            ) {
                listOf(
                    null to "Все",
                    "pool" to "Бассейны",
                    "slide" to "Горки",
                    "hall" to "Холлы",
                    "spa" to "СПА",
                    "kids" to "Детские"
                ).forEach { (value, label) ->
                    FilterChip(
                        selected = state.type == value,
                        onClick = { viewModel.setType(value) },
                        label = { Text(label) }
                    )
                }
            }
            if (state.search.isNotEmpty() || state.type != null) {
                Row(
                    Modifier
                        .fillMaxWidth()
                        .padding(horizontal = 8.dp),
                    horizontalArrangement = Arrangement.End
                ) {
                    TextButton(onClick = viewModel::resetFilters) {
                        Icon(Icons.Default.Close, contentDescription = null)
                        Spacer(Modifier.width(4.dp))
                        Text("Сбросить фильтры")
                    }
                }
            }

            when {
                state.error != null -> ErrorCard(state.error!!, onRetry = viewModel::refresh)
                state.loading -> LoadingBox()
                state.zones.isEmpty() -> EmptyState(
                    Icons.Default.Pool,
                    "Зоны не найдены",
                    "Измените фильтр или добавьте новую зону."
                )
                else -> LazyColumn(contentPadding = PaddingValues(bottom = 96.dp)) {
                    items(state.zones, key = { it.id }) { zone ->
                        ZoneCard(zone) { editZoneId = zone.id }
                    }
                }
            }
        }
    }

    editZone?.let { zone ->
        EditZoneDialog(
            zone = zone,
            onDismiss = { editZoneId = null },
            onSave = { name, type, capacity, area, status ->
                viewModel.update(zone.id, name, type, capacity, area, status)
                editZoneId = null
            },
            onDelete = {
                viewModel.delete(zone.id)
                editZoneId = null
            }
        )
    }

    if (showAdd) {
        AddZoneDialog(
            onDismiss = { showAdd = false },
            onSave = { name, type, capacity, area ->
                viewModel.add(name, type, capacity, area)
                showAdd = false
            }
        )
    }
}

@Composable
private fun ZoneCard(zone: Zone, onClick: () -> Unit) {
    val loadColor = when {
        zone.loadPercent > 100 -> Danger
        zone.loadPercent > 80 -> Warning
        else -> Success
    }
    Card(
        Modifier
            .fillMaxWidth()
            .padding(horizontal = 16.dp, vertical = 5.dp)
            .clickable(onClick = onClick),
        colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface)
    ) {
        Column(Modifier.padding(16.dp)) {
            Row(
                Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically
            ) {
                Text(
                    zone.name,
                    style = MaterialTheme.typography.titleMedium,
                    modifier = Modifier.weight(1f)
                )
                TagBadge(
                    Formats.zoneStatusLabel(zone.status),
                    zoneStatusColor(zone.status)
                )
            }
            Spacer(Modifier.height(2.dp))
            Text(
                "${Formats.zoneTypeLabel(zone.zoneType)} · ${zone.areaM2} м² · до ${zone.capacity} чел.",
                style = MaterialTheme.typography.bodyMedium,
                color = MaterialTheme.colorScheme.onSurfaceVariant
            )
            Spacer(Modifier.height(12.dp))
            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
                Text(
                    "Посетителей: ${zone.visitors}",
                    style = MaterialTheme.typography.labelMedium
                )
                Text(
                    "${zone.loadPercent.toInt()} %",
                    style = MaterialTheme.typography.labelMedium,
                    color = loadColor,
                    fontWeight = FontWeight.SemiBold
                )
            }
            Spacer(Modifier.height(4.dp))
            LinearProgressIndicator(
                progress = { (zone.loadPercent / 100.0).coerceIn(0.0, 1.0).toFloat() },
                modifier = Modifier
                    .fillMaxWidth()
                    .height(7.dp),
                color = loadColor,
                trackColor = MaterialTheme.colorScheme.surfaceVariant
            )
        }
    }
}

@Composable
private fun EditZoneDialog(
    zone: Zone,
    onDismiss: () -> Unit,
    onSave: (String, String, Int, Double, String) -> Unit,
    onDelete: () -> Unit
) {
    var name by rememberSaveable(zone.id) { mutableStateOf(zone.name) }
    var type by rememberSaveable(zone.id) { mutableStateOf(zone.zoneType) }
    var capacity by rememberSaveable(zone.id) { mutableStateOf(zone.capacity.toString()) }
    var area by rememberSaveable(zone.id) { mutableStateOf(zone.areaM2.toString()) }
    var status by rememberSaveable(zone.id) { mutableStateOf(zone.status) }
    var confirmDelete by rememberSaveable { mutableStateOf(false) }

    val areaValue = area.replace(',', '.').toDoubleOrNull()
    val valid = name.trim().length in 3..60 &&
        capacity.toIntOrNull() in 1..500 &&
        areaValue != null && areaValue > 0

    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text(zone.name) },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                OutlinedTextField(
                    value = name,
                    onValueChange = { name = it.take(60) },
                    label = { Text("Название") },
                    singleLine = true,
                    isError = name.trim().length !in 3..60
                )
                DropdownField(
                    label = "Тип зоны",
                    options = listOf(
                        "pool" to "Бассейн",
                        "slide" to "Горка",
                        "hall" to "Холл / зона отдыха",
                        "spa" to "СПА",
                        "kids" to "Детская зона"
                    ),
                    selected = type,
                    onSelect = { type = it ?: "pool" }
                )
                OutlinedTextField(
                    value = capacity,
                    onValueChange = { value ->
                        if (value.length <= 3 && value.all(Char::isDigit)) capacity = value
                    },
                    label = { Text("Вместимость, человек") },
                    singleLine = true,
                    isError = capacity.toIntOrNull() !in 1..500
                )
                OutlinedTextField(
                    value = area,
                    onValueChange = { area = it.take(8) },
                    label = { Text("Площадь, м²") },
                    singleLine = true,
                    isError = areaValue != null && areaValue <= 0
                )
                DropdownField(
                    label = "Статус зоны",
                    options = listOf(
                        "open" to "Открыта",
                        "closed" to "Закрыта",
                        "maintenance" to "Обслуживание"
                    ),
                    selected = status,
                    onSelect = { status = it ?: "open" }
                )
                Text(
                    "Загрузка: ${zone.visitors} из ${zone.capacity} чел. (${zone.loadPercent.toInt()} %)",
                    style = MaterialTheme.typography.bodyMedium
                )
                TextButton(
                    onClick = { confirmDelete = true },
                    modifier = Modifier.align(Alignment.Start)
                ) {
                    Icon(
                        Icons.Default.Delete,
                        contentDescription = null,
                        tint = MaterialTheme.colorScheme.error
                    )
                    Spacer(Modifier.width(4.dp))
                    Text("Удалить зону", color = MaterialTheme.colorScheme.error)
                }
                Text(
                    "Удаление возможно только для зоны без оборудования, смен, " +
                        "происшествий и замеров посещаемости.",
                    style = MaterialTheme.typography.labelMedium,
                    color = MaterialTheme.colorScheme.onSurfaceVariant
                )
            }
        },
        confirmButton = {
            Button(
                onClick = {
                    onSave(name.trim(), type, capacity.toInt(), areaValue ?: 0.0, status)
                },
                enabled = valid
            ) { Text("Сохранить") }
        },
        dismissButton = {
            TextButton(onClick = onDismiss) { Text("Отмена") }
        }
    )

    if (confirmDelete) {
        ConfirmDialog(
            title = "Удалить зону?",
            text = "Если у зоны есть связанные записи, база данных отклонит удаление. " +
                "Это защита истории.",
            confirmText = "Удалить",
            destructive = true,
            onConfirm = onDelete,
            onDismiss = { confirmDelete = false }
        )
    }
}

@Composable
private fun AddZoneDialog(
    onDismiss: () -> Unit,
    onSave: (String, String, Int, Double) -> Unit
) {
    var name by rememberSaveable { mutableStateOf("") }
    var type by rememberSaveable { mutableStateOf("pool") }
    var capacity by rememberSaveable { mutableStateOf("") }
    var area by rememberSaveable { mutableStateOf("") }

    val valid = name.trim().length >= 3 &&
        capacity.toIntOrNull() in 1..500 &&
        (area.replace(',', '.').toDoubleOrNull() ?: 0.0) > 0

    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text("Новая зона") },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                OutlinedTextField(
                    value = name,
                    onValueChange = { name = it.take(60) },
                    label = { Text("Название") },
                    singleLine = true
                )
                DropdownField(
                    label = "Тип зоны",
                    options = listOf(
                        "pool" to "Бассейн",
                        "slide" to "Горка",
                        "hall" to "Холл / зона отдыха",
                        "spa" to "СПА",
                        "kids" to "Детская зона"
                    ),
                    selected = type,
                    onSelect = { type = it ?: "pool" }
                )
                OutlinedTextField(
                    value = capacity,
                    onValueChange = {
                        if (it.length <= 3 && it.all(Char::isDigit)) capacity = it
                    },
                    label = { Text("Вместимость, человек") },
                    singleLine = true
                )
                OutlinedTextField(
                    value = area,
                    onValueChange = { area = it.take(8) },
                    label = { Text("Площадь, м²") },
                    singleLine = true
                )
            }
        },
        confirmButton = {
            Button(
                onClick = {
                    onSave(
                        name.trim(),
                        type,
                        capacity.toInt(),
                        (area.replace(',', '.').toDouble())
                    )
                },
                enabled = valid
            ) { Text("Добавить") }
        },
        dismissButton = {
            TextButton(onClick = onDismiss) { Text("Отмена") }
        }
    )
}
