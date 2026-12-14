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
import androidx.compose.material.icons.filled.Close
import androidx.compose.material.icons.filled.Search
import androidx.compose.material.icons.filled.Sort
import androidx.compose.material3.DropdownMenu
import androidx.compose.material3.DropdownMenuItem
import androidx.compose.material3.FilterChip
import androidx.compose.material3.FloatingActionButton
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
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

@Composable
fun IncidentsScreen(
    onCreateIncident: () -> Unit,
    onIncidentClick: (Long) -> Unit,
    viewModel: IncidentsViewModel = viewModel()
) {
    val state by viewModel.state.collectAsState()
    var sortMenu by remember { mutableStateOf(false) }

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
                verticalAlignment = androidx.compose.ui.Alignment.CenterVertically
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

            Spacer(Modifier.height(4.dp))

            when {
                state.error != null -> ErrorCard(state.error!!, onRetry = viewModel::refresh)
                state.loading -> LoadingBox()
                state.items.isEmpty() -> EmptyState(
                    icon = Icons.Default.Search,
                    title = "Ничего не найдено",
                    text = "Измените поисковый запрос или сбросьте фильтры."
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
