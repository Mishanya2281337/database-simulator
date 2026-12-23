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
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Add
import androidx.compose.material.icons.filled.Close
import androidx.compose.material.icons.filled.DateRange
import androidx.compose.material.icons.filled.Search
import androidx.compose.material.icons.filled.Sort
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.DatePicker
import androidx.compose.material3.DatePickerDialog
import androidx.compose.material3.DropdownMenu
import androidx.compose.material3.DropdownMenuItem
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.FilterChip
import androidx.compose.material3.FloatingActionButton
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.rememberDatePickerState
import androidx.compose.runtime.Composable
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import androidx.lifecycle.viewmodel.compose.viewModel
import ru.waterpark.admin.data.IncidentSort
import ru.waterpark.admin.ui.components.EmptyState
import ru.waterpark.admin.ui.components.ErrorCard
import ru.waterpark.admin.ui.components.IncidentCard
import ru.waterpark.admin.ui.components.LoadingBox
import ru.waterpark.admin.ui.components.ScreenHeader
import ru.waterpark.admin.vm.IncidentsViewModel
import java.time.Instant
import java.time.LocalDate
import java.time.ZoneOffset
import java.time.format.DateTimeFormatter

@Composable
fun IncidentsScreen(
    onCreateIncident: () -> Unit,
    onIncidentClick: (Long) -> Unit,
    viewModel: IncidentsViewModel = viewModel()
) {
    val state by viewModel.state.collectAsState()
    var sortMenu by rememberSaveable { mutableStateOf(false) }
    val today = LocalDate.now()
    val defaultFrom = today.minusDays(29)
    val activeFilters = state.search.isNotEmpty() ||
        state.status != null ||
        state.minCriticality != null ||
        state.sort != IncidentSort.NEWEST ||
        state.from != defaultFrom ||
        state.to != today ||
        state.periodError != null

    Scaffold(
        containerColor = MaterialTheme.colorScheme.background,
        topBar = {
            ScreenHeader(
                title = "Происшествия",
                subtitle = when {
                    state.loading -> "Загрузка…"
                    else -> "Найдено записей: ${state.items.size}"
                },
                actions = {
                    IconButton(onClick = { sortMenu = true }) {
                        Icon(Icons.Default.Sort, contentDescription = "Сортировка")
                    }
                    DropdownMenu(expanded = sortMenu, onDismissRequest = { sortMenu = false }) {
                        IncidentSort.entries.forEach { sort ->
                            DropdownMenuItem(
                                text = { Text(sort.label) },
                                onClick = {
                                    viewModel.setSort(sort)
                                    sortMenu = false
                                }
                            )
                        }
                    }
                }
            )
        },
        floatingActionButton = {
            FloatingActionButton(onClick = onCreateIncident) {
                Icon(Icons.Default.Add, contentDescription = "Новое происшествие")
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
                placeholder = { Text("Зона, тип или описание") },
                leadingIcon = {
                    Icon(Icons.Default.Search, contentDescription = null)
                },
                trailingIcon = {
                    if (state.search.isNotEmpty()) {
                        IconButton(onClick = { viewModel.setSearch("") }) {
                            Icon(Icons.Default.Close, contentDescription = "Очистить")
                        }
                    }
                },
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
                    "new" to "Новые",
                    "in_progress" to "В работе",
                    "resolved" to "Решено",
                    "closed" to "Закрыто"
                ).forEach { (value, label) ->
                    FilterChip(
                        selected = state.status == value,
                        onClick = { viewModel.setStatus(value) },
                        label = { Text(label) }
                    )
                }
            }

            Row(
                Modifier
                    .fillMaxWidth()
                    .horizontalScroll(rememberScrollState())
                    .padding(horizontal = 16.dp),
                horizontalArrangement = Arrangement.spacedBy(8.dp),
                verticalAlignment = Alignment.CenterVertically
            ) {
                Text(
                    "Критичность:",
                    style = MaterialTheme.typography.labelMedium,
                    color = MaterialTheme.colorScheme.onSurfaceVariant
                )
                listOf(
                    null to "Все",
                    1 to "Низкая+",
                    2 to "Средняя+",
                    3 to "Высокая"
                ).forEach { (value, label) ->
                    FilterChip(
                        selected = state.minCriticality == value,
                        onClick = { viewModel.setCriticality(value) },
                        label = { Text(label) }
                    )
                }
            }

            Row(
                Modifier
                    .fillMaxWidth()
                    .horizontalScroll(rememberScrollState())
                    .padding(horizontal = 16.dp),
                horizontalArrangement = Arrangement.spacedBy(8.dp),
                verticalAlignment = Alignment.CenterVertically
            ) {
                Text(
                    "Период:",
                    style = MaterialTheme.typography.labelMedium,
                    color = MaterialTheme.colorScheme.onSurfaceVariant
                )
                listOf(7L to "7 дней", 30L to "30 дней", 90L to "90 дней").forEach { (days, label) ->
                    val from = today.minusDays(days - 1)
                    FilterChip(
                        selected = state.from == from && state.to == today,
                        onClick = { viewModel.setPeriod(from, today) },
                        label = { Text(label) }
                    )
                }
                val allFrom = LocalDate.of(2000, 1, 1)
                FilterChip(
                    selected = state.from == allFrom && state.to == today,
                    onClick = { viewModel.setPeriod(allFrom, today) },
                    label = { Text("Все") }
                )
            }

            Row(
                Modifier
                    .fillMaxWidth()
                    .padding(horizontal = 12.dp),
                horizontalArrangement = Arrangement.spacedBy(8.dp)
            ) {
                IncidentDateField(
                    label = "Начало",
                    date = state.from,
                    modifier = Modifier.weight(1f),
                    onSelect = { viewModel.setPeriod(it, state.to) }
                )
                IncidentDateField(
                    label = "Конец",
                    date = state.to,
                    modifier = Modifier.weight(1f),
                    onSelect = { viewModel.setPeriod(state.from, it) }
                )
            }

            if (state.periodError != null) {
                Text(
                    state.periodError!!,
                    style = MaterialTheme.typography.labelMedium,
                    color = MaterialTheme.colorScheme.error,
                    modifier = Modifier.padding(horizontal = 16.dp, vertical = 4.dp)
                )
            }

            if (activeFilters) {
                Row(
                    Modifier
                        .fillMaxWidth()
                        .padding(horizontal = 8.dp),
                    horizontalArrangement = Arrangement.End
                ) {
                    TextButton(onClick = viewModel::resetFilters) {
                        Icon(Icons.Default.Close, contentDescription = null, Modifier.size(16.dp))
                        Spacer(Modifier.width(4.dp))
                        Text("Сбросить фильтры")
                    }
                }
            }

            Spacer(Modifier.height(4.dp))

            when {
                state.error != null -> ErrorCard(state.error!!, onRetry = viewModel::refresh)
                state.loading -> LoadingBox()
                state.items.isEmpty() -> EmptyState(
                    icon = Icons.Default.Search,
                    title = "Ничего не найдено",
                    text = "Измените поисковый запрос, период или сбросьте фильтры."
                )
                else -> LazyColumn(
                    contentPadding = PaddingValues(bottom = 96.dp)
                ) {
                    items(state.items, key = { it.id }) { incident ->
                        IncidentCard(
                            incident = incident,
                            onClick = { onIncidentClick(incident.id) }
                        )
                    }
                }
            }
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun IncidentDateField(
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
        Column(Modifier.padding(horizontal = 12.dp, vertical = 8.dp)) {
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
                    pickerState.selectedDateMillis?.let { millis ->
                        onSelect(Instant.ofEpochMilli(millis).atZone(ZoneOffset.UTC).toLocalDate())
                    }
                    show = false
                }) { Text("Выбрать") }
            },
            dismissButton = {
                TextButton(onClick = { show = false }) { Text("Отмена") }
            }
        ) {
            DatePicker(state = pickerState)
        }
    }
}
