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
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Check
import androidx.compose.material.icons.filled.Info
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.FilterChip
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import androidx.lifecycle.viewmodel.compose.viewModel
import ru.waterpark.admin.ui.components.CriticalityBadge
import ru.waterpark.admin.ui.components.DropdownField
import ru.waterpark.admin.ui.components.ErrorCard
import ru.waterpark.admin.ui.components.LoadingBox
import ru.waterpark.admin.ui.components.ScreenHeader
import ru.waterpark.admin.ui.components.criticalityColor
import ru.waterpark.admin.util.Formats
import ru.waterpark.admin.vm.CreateIncidentViewModel

@Composable
fun CreateIncidentScreen(
    onBack: () -> Unit,
    onCreated: (Long) -> Unit,
    viewModel: CreateIncidentViewModel = viewModel()
) {
    val state by viewModel.state.collectAsState()

    var zoneId by rememberSaveable { mutableStateOf<Long?>(null) }
    var typeId by rememberSaveable { mutableStateOf<Long?>(null) }
    var equipmentId by rememberSaveable { mutableStateOf<Long?>(null) }
    var criticality by rememberSaveable { mutableStateOf(2) }
    var description by rememberSaveable { mutableStateOf("") }
    var localError by rememberSaveable { mutableStateOf<String?>(null) }

    LaunchedEffect(zoneId) {
        viewModel.loadEquipment(zoneId)
    }

    Scaffold(
        containerColor = MaterialTheme.colorScheme.background,
        topBar = {
            ScreenHeader(
                title = "Новое происшествие",
                subtitle = "Регистрация в журнале АРМ",
                onBack = onBack
            )
        }
    ) { padding ->
        if (state.loading) {
            LoadingBox(Modifier.padding(padding))
            return@Scaffold
        }
        LazyColumn(
            Modifier
                .fillMaxSize()
                .padding(padding),
            contentPadding = PaddingValues(16.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp)
        ) {
            if (state.error != null) {
                item { ErrorCard(state.error!!) }
            }
            if (localError != null) {
                item { ErrorCard(localError!!) }
            }

            item {
                Card(
                    colors = CardDefaults.cardColors(
                        containerColor = MaterialTheme.colorScheme.primaryContainer
                    )
                ) {
                    Row(
                        Modifier.padding(14.dp),
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        Icon(Icons.Default.Info, contentDescription = null)
                        Spacer(Modifier.height(0.dp))
                        Text(
                            "  Автор: ${state.adminName.ifBlank { "текущий администратор" }} · " +
                                "администратор смены. После сохранения происшествие получит статус «Новое».",
                            style = MaterialTheme.typography.bodyMedium,
                            color = MaterialTheme.colorScheme.onPrimaryContainer
                        )
                    }
                }
            }

            item {
                DropdownField(
                    label = "Зона",
                    options = state.zones.map { it.id to it.name },
                    selected = zoneId,
                    onSelect = {
                        if (zoneId != it) equipmentId = null
                        zoneId = it
                    },
                    placeholder = "Выберите зону"
                )
            }

            item {
                DropdownField(
                    label = "Тип происшествия",
                    options = state.types.map { it.id to it.title },
                    selected = typeId,
                    onSelect = { selected ->
                        typeId = selected
                        state.types.firstOrNull { it.id == selected }?.let {
                            criticality = it.defaultCriticality
                        }
                    },
                    placeholder = "Выберите тип"
                )
            }

            item {
                Text("Критичность", style = MaterialTheme.typography.titleMedium)
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    (1..3).forEach { level ->
                        FilterChip(
                            selected = criticality == level,
                            onClick = { criticality = level },
                            label = { Text(Formats.criticalityLabel(level)) },
                            leadingIcon = if (criticality == level) {
                                {
                                    Icon(
                                        Icons.Default.Check,
                                        contentDescription = null,
                                        tint = criticalityColor(level)
                                    )
                                }
                            } else null
                        )
                    }
                }
            }

            item {
                DropdownField(
                    label = "Оборудование (необязательно)",
                    options = listOf<Pair<Long?, String>>(null to "Без оборудования") +
                        state.equipment.map { it.id to "${it.code} · ${Formats.equipmentKindLabel(it.kind)}" },
                    selected = equipmentId,
                    onSelect = { equipmentId = it },
                    placeholder = "Не связано с оборудованием"
                )
            }

            item {
                OutlinedTextField(
                    value = description,
                    onValueChange = {
                        if (it.length <= 500) {
                            description = it
                            if (localError != null) localError = null
                        }
                    },
                    label = { Text("Описание происшествия") },
                    placeholder = { Text("Что произошло, где и при каких обстоятельствах") },
                    minLines = 4,
                    modifier = Modifier.fillMaxWidth(),
                    isError = description.isNotEmpty() && description.trim().length < 5,
                    supportingText = {
                        Text("${description.length}/500, минимум 5 символов")
                    }
                )
            }

            item {
                Button(
                    onClick = {
                        when {
                            zoneId == null -> localError = "Выберите зону."
                            typeId == null -> localError = "Выберите тип происшествия."
                            description.trim().length < 5 ->
                                localError = "Опишите происшествие (не менее 5 символов)."
                            else -> viewModel.create(
                                zoneId = zoneId!!,
                                typeId = typeId!!,
                                equipmentId = equipmentId,
                                criticality = criticality,
                                description = description.trim(),
                                onSuccess = onCreated,
                                onError = { localError = it }
                            )
                        }
                    },
                    enabled = !state.saving,
                    modifier = Modifier
                        .fillMaxWidth()
                        .height(52.dp)
                ) {
                    if (state.saving) {
                        CircularProgressIndicator(
                            modifier = Modifier.height(20.dp),
                            strokeWidth = 2.dp,
                            color = MaterialTheme.colorScheme.onPrimary
                        )
                    } else {
                        Text("Зарегистрировать происшествие")
                    }
                }
            }

            item {
                Card(
                    colors = CardDefaults.cardColors(
                        containerColor = MaterialTheme.colorScheme.surfaceVariant.copy(alpha = 0.5f)
                    )
                ) {
                    Column(Modifier.padding(14.dp)) {
                        Text("Правила регистрации", style = MaterialTheme.typography.titleMedium)
                        Spacer(Modifier.height(6.dp))
                        Text(
                            "• зона и тип выбираются только из справочников;\n" +
                                "• критичность принимает значения 1–3;\n" +
                                "• описание обязательно и ограничено 500 символами;\n" +
                                "• запись и событие «Зарегистрировано» сохраняются одной транзакцией.",
                            style = MaterialTheme.typography.bodyMedium
                        )
                    }
                }
            }
        }
    }
}
