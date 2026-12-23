package ru.waterpark.admin.ui.screens

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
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
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.AddComment
import androidx.compose.material.icons.filled.CheckCircle
import androidx.compose.material.icons.filled.History
import androidx.compose.material.icons.filled.Lock
import androidx.compose.material.icons.filled.PlayArrow
import androidx.compose.material.icons.filled.Refresh
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.Divider
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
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
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.lifecycle.viewmodel.compose.viewModel
import ru.waterpark.admin.data.IncidentDetails
import ru.waterpark.admin.data.IncidentEvent
import ru.waterpark.admin.ui.components.ConfirmDialog
import ru.waterpark.admin.ui.components.CriticalityBadge
import ru.waterpark.admin.ui.components.EmptyState
import ru.waterpark.admin.ui.components.ErrorCard
import ru.waterpark.admin.ui.components.InfoRow
import ru.waterpark.admin.ui.components.LoadingBox
import ru.waterpark.admin.ui.components.ScreenHeader
import ru.waterpark.admin.ui.components.StatusBadge
import ru.waterpark.admin.ui.components.TextInputDialog
import ru.waterpark.admin.ui.components.statusColor
import ru.waterpark.admin.util.Formats
import ru.waterpark.admin.vm.IncidentDetailViewModel

@Composable
fun IncidentDetailScreen(
    incidentId: Long,
    onBack: () -> Unit,
    viewModel: IncidentDetailViewModel = viewModel()
) {
    val state by viewModel.state.collectAsState()
    val snackbar = remember { SnackbarHostState() }

    var showResolve by rememberSaveable { mutableStateOf(false) }
    var showReopen by rememberSaveable { mutableStateOf(false) }
    var showComment by rememberSaveable { mutableStateOf(false) }
    var showClose by rememberSaveable { mutableStateOf(false) }

    LaunchedEffect(incidentId) { viewModel.load(incidentId) }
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
                title = "Происшествие #$incidentId",
                subtitle = state.incident?.typeTitle,
                onBack = onBack,
                actions = {
                    IconButton(onClick = { showComment = true }) {
                        Icon(Icons.Default.AddComment, contentDescription = "Комментарий")
                    }
                }
            )
        },
        snackbarHost = { SnackbarHost(snackbar) }
    ) { padding ->
        when {
            state.loading && state.incident == null -> LoadingBox(Modifier.padding(padding))
            state.incident == null -> Column(
                Modifier
                    .fillMaxSize()
                    .padding(padding)
            ) {
                ErrorCard(state.error ?: "Происшествие не найдено", onRetry = {
                    viewModel.load(incidentId)
                })
            }
            else -> {
                val incident = state.incident!!
                LazyColumn(
                    Modifier
                        .fillMaxSize()
                        .padding(padding),
                    contentPadding = PaddingValues(16.dp),
                    verticalArrangement = Arrangement.spacedBy(12.dp)
                ) {
                    item { IncidentHeaderCard(incident) }

                    item {
                        Card(
                            colors = CardDefaults.cardColors(
                                containerColor = MaterialTheme.colorScheme.surface
                            )
                        ) {
                            Column(Modifier.padding(16.dp)) {
                                InfoRow("Зона", incident.zoneName)
                                InfoRow("Тип", incident.typeTitle)
                                InfoRow("Критичность", Formats.criticalityLabel(incident.criticality))
                                InfoRow("Зарегистрировал", incident.reportedByName)
                                InfoRow("Открыто", Formats.ui(incident.openedAt))
                                if (incident.resolvedAt != null) {
                                    InfoRow("Решено", Formats.ui(incident.resolvedAt))
                                }
                                InfoRow(
                                    "Длительность",
                                    Formats.durationText(incident.durationMinutes)
                                )
                                InfoRow("Оборудование", incident.equipmentCode ?: "не связано")
                            }
                        }
                    }

                    item {
                        Card(
                            colors = CardDefaults.cardColors(
                                containerColor = MaterialTheme.colorScheme.surface
                            )
                        ) {
                            Column(Modifier.padding(16.dp)) {
                                Text("Описание", style = MaterialTheme.typography.titleMedium)
                                Spacer(Modifier.height(6.dp))
                                Text(
                                    incident.description,
                                    style = MaterialTheme.typography.bodyLarge
                                )
                                if (incident.resolution != null) {
                                    Spacer(Modifier.height(14.dp))
                                    Divider()
                                    Spacer(Modifier.height(10.dp))
                                    Text(
                                        "Решение",
                                        style = MaterialTheme.typography.titleMedium,
                                        color = MaterialTheme.colorScheme.secondary
                                    )
                                    Spacer(Modifier.height(4.dp))
                                    Text(
                                        incident.resolution,
                                        style = MaterialTheme.typography.bodyMedium
                                    )
                                }
                            }
                        }
                    }

                    item {
                        Card(
                            colors = CardDefaults.cardColors(
                                containerColor = MaterialTheme.colorScheme.surface
                            )
                        ) {
                            Column(Modifier.padding(16.dp)) {
                                ActionButtons(
                                    incident = incident,
                                    busy = state.busy,
                                    onTake = viewModel::take,
                                    onResolve = { showResolve = true },
                                    onClose = { showClose = true },
                                    onReopen = { showReopen = true }
                                )
                            }
                        }
                    }

                    item {
                        Row(
                            Modifier.padding(top = 4.dp),
                            verticalAlignment = Alignment.CenterVertically
                        ) {
                            Icon(
                                Icons.Default.History,
                                contentDescription = null,
                                tint = MaterialTheme.colorScheme.primary
                            )
                            Spacer(Modifier.width(8.dp))
                            Text("История обработки", style = MaterialTheme.typography.titleLarge)
                        }
                    }

                    items(state.events, key = { it.id }) { event ->
                        EventRow(event)
                    }

                    item { Spacer(Modifier.height(24.dp)) }
                }
            }
        }
    }

    if (showResolve) {
        TextInputDialog(
            title = "Зафиксировать решение",
            label = "Что было сделано",
            minLength = 5,
            confirmText = "Решить",
            onConfirm = {
                showResolve = false
                viewModel.resolve(it)
            },
            onDismiss = { showResolve = false }
        )
    }
    if (showReopen) {
        TextInputDialog(
            title = "Вернуть в работу",
            label = "Причина возврата",
            minLength = 3,
            confirmText = "Вернуть",
            onConfirm = {
                showReopen = false
                viewModel.reopen(it)
            },
            onDismiss = { showReopen = false }
        )
    }
    if (showComment) {
        TextInputDialog(
            title = "Добавить комментарий",
            label = "Комментарий к происшествию",
            minLength = 3,
            confirmText = "Добавить",
            onConfirm = {
                showComment = false
                viewModel.comment(it)
            },
            onDismiss = { showComment = false }
        )
    }
    if (showClose) {
        ConfirmDialog(
            title = "Закрыть происшествие?",
            text = "Закрытое происшествие сохраняется в истории. " +
                "Статус «Закрыто» является конечным.",
            confirmText = "Закрыть",
            onConfirm = viewModel::close,
            onDismiss = { showClose = false }
        )
    }
}

@Composable
private fun IncidentHeaderCard(incident: IncidentDetails) {
    Card(
        colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface)
    ) {
        Column(Modifier.padding(16.dp)) {
            Row(
                Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically
            ) {
                StatusBadge(incident.status)
                CriticalityBadge(incident.criticality)
            }
            Spacer(Modifier.height(12.dp))
            Text(incident.typeTitle, style = MaterialTheme.typography.headlineMedium)
            Spacer(Modifier.height(4.dp))
            Text(
                "${incident.zoneName} · ${Formats.ui(incident.openedAt)}",
                style = MaterialTheme.typography.bodyMedium,
                color = MaterialTheme.colorScheme.onSurfaceVariant
            )
            Spacer(Modifier.height(14.dp))
            StatusStepper(incident.status)
        }
    }
}

@Composable
private fun StatusStepper(status: String) {
    val steps = listOf("new" to "Новое", "in_progress" to "В работе", "resolved" to "Решено", "closed" to "Закрыто")
    val current = steps.indexOfFirst { it.first == status }.coerceAtLeast(0)
    Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
        steps.forEachIndexed { index, (key, label) ->
            Column(
                horizontalAlignment = Alignment.CenterHorizontally,
                modifier = Modifier.weight(1f)
            ) {
                Box(
                    Modifier
                        .size(if (index <= current) 22.dp else 16.dp)
                        .background(
                            if (index <= current) statusColor(key)
                            else MaterialTheme.colorScheme.surfaceVariant,
                            CircleShape
                        ),
                    contentAlignment = Alignment.Center
                ) {
                    if (index <= current) {
                        Text(
                            "✓",
                            color = Color.White,
                            style = MaterialTheme.typography.labelMedium,
                            fontWeight = FontWeight.Bold
                        )
                    }
                }
                Spacer(Modifier.height(3.dp))
                Text(
                    label,
                    style = MaterialTheme.typography.labelMedium,
                    color = if (index <= current) {
                        MaterialTheme.colorScheme.onSurface
                    } else {
                        MaterialTheme.colorScheme.onSurfaceVariant
                    }
                )
            }
        }
    }
}

@Composable
private fun ActionButtons(
    incident: IncidentDetails,
    busy: Boolean,
    onTake: () -> Unit,
    onResolve: () -> Unit,
    onClose: () -> Unit,
    onReopen: () -> Unit
) {
    Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
        Text("Действия", style = MaterialTheme.typography.titleMedium)
        when (incident.status) {
            "new" -> Button(
                onClick = onTake,
                enabled = !busy,
                modifier = Modifier.fillMaxWidth()
            ) {
                Icon(Icons.Default.PlayArrow, contentDescription = null)
                Spacer(Modifier.width(6.dp))
                Text("Взять в работу")
            }
            "in_progress" -> Button(
                onClick = onResolve,
                enabled = !busy,
                modifier = Modifier.fillMaxWidth()
            ) {
                Icon(Icons.Default.CheckCircle, contentDescription = null)
                Spacer(Modifier.width(6.dp))
                Text("Зафиксировать решение")
            }
            "resolved" -> {
                Button(
                    onClick = onClose,
                    enabled = !busy,
                    modifier = Modifier.fillMaxWidth()
                ) {
                    Icon(Icons.Default.Lock, contentDescription = null)
                    Spacer(Modifier.width(6.dp))
                    Text("Закрыть происшествие")
                }
                OutlinedButton(
                    onClick = onReopen,
                    enabled = !busy,
                    modifier = Modifier.fillMaxWidth()
                ) {
                    Icon(Icons.Default.Refresh, contentDescription = null)
                    Spacer(Modifier.width(6.dp))
                    Text("Вернуть в работу")
                }
            }
            else -> Text(
                "Происшествие закрыто. Допустимых переходов нет — запись хранится в истории.",
                style = MaterialTheme.typography.bodyMedium,
                color = MaterialTheme.colorScheme.onSurfaceVariant
            )
        }
    }
}

@Composable
private fun EventRow(event: IncidentEvent) {
    Row(Modifier.fillMaxWidth()) {
        Column(horizontalAlignment = Alignment.CenterHorizontally) {
            Box(
                Modifier
                    .size(34.dp)
                    .background(
                        MaterialTheme.colorScheme.primaryContainer,
                        RoundedCornerShape(50)
                    ),
                contentAlignment = Alignment.Center
            ) {
                Text(Formats.actionIcon(event.action), color = MaterialTheme.colorScheme.primary)
            }
            Box(
                Modifier
                    .width(2.dp)
                    .height(54.dp)
                    .background(MaterialTheme.colorScheme.surfaceVariant)
            )
        }
        Spacer(Modifier.width(12.dp))
        Card(
            Modifier
                .weight(1f)
                .padding(bottom = 8.dp),
            colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface)
        ) {
            Column(Modifier.padding(12.dp)) {
                Row(
                    Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceBetween
                ) {
                    Text(
                        Formats.actionLabel(event.action),
                        style = MaterialTheme.typography.titleMedium
                    )
                    Text(
                        Formats.ui(event.createdAt),
                        style = MaterialTheme.typography.labelMedium,
                        color = MaterialTheme.colorScheme.onSurfaceVariant
                    )
                }
                Text(
                    event.staffName,
                    style = MaterialTheme.typography.bodyMedium,
                    color = MaterialTheme.colorScheme.primary
                )
                if (!event.comment.isNullOrBlank()) {
                    Spacer(Modifier.height(4.dp))
                    Text(event.comment, style = MaterialTheme.typography.bodyMedium)
                }
            }
        }
    }
}
