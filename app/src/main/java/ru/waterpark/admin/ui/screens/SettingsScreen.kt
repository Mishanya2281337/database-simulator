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
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.DeleteSweep
import androidx.compose.material.icons.filled.Groups
import androidx.compose.material.icons.filled.Storage
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.Divider
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Scaffold
import androidx.compose.material3.SnackbarHost
import androidx.compose.material3.SnackbarHostState
import androidx.compose.material3.Text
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
import ru.waterpark.admin.ui.components.ConfirmDialog
import ru.waterpark.admin.ui.components.ErrorCard
import ru.waterpark.admin.ui.components.InfoRow
import ru.waterpark.admin.ui.components.LoadingBox
import ru.waterpark.admin.ui.components.ScreenHeader
import ru.waterpark.admin.vm.SettingsViewModel

@Composable
fun SettingsScreen(
    onBack: () -> Unit,
    onOpenResources: () -> Unit = {},
    viewModel: SettingsViewModel = viewModel()
) {
    val state by viewModel.state.collectAsState()
    val snackbar = remember { SnackbarHostState() }
    var confirmReset by remember { mutableStateOf(false) }

    LaunchedEffect(state.message) {
        state.message?.let {
            snackbar.showSnackbar(it)
            viewModel.consumeMessage()
        }
    }

    Scaffold(
        containerColor = MaterialTheme.colorScheme.background,
        topBar = { ScreenHeader("Настройки", "База данных и сведения", onBack) },
        snackbarHost = { SnackbarHost(snackbar) }
    ) { padding ->
        LazyColumn(
            Modifier
                .fillMaxSize()
                .padding(padding),
            contentPadding = PaddingValues(16.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp)
        ) {
            if (state.error != null) {
                item { ErrorCard(state.error!!, onRetry = viewModel::refresh) }
            }
            if (state.loading && state.stats == null) {
                item { LoadingBox() }
            }

            state.stats?.let { stats ->
                item {
                    Card(
                        colors = CardDefaults.cardColors(
                            containerColor = MaterialTheme.colorScheme.surface
                        )
                    ) {
                        Column(Modifier.padding(16.dp)) {
                            Row(verticalAlignment = Alignment.CenterVertically) {
                                Icon(
                                    Icons.Default.Storage,
                                    contentDescription = null,
                                    tint = MaterialTheme.colorScheme.primary
                                )
                                Spacer(Modifier.width(8.dp))
                                Text("Локальная база SQLite", style = MaterialTheme.typography.titleLarge)
                            }
                            Spacer(Modifier.height(10.dp))
                            InfoRow("Файл", stats.path.replace('\\', '/').substringAfterLast('/'))
                            InfoRow("Размер", "${stats.sizeKb} КБ")
                            InfoRow("Версия схемы", stats.version.toString())
                            InfoRow("Происшествий", stats.incidents.toString())
                            InfoRow("Событий истории", stats.events.toString())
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
                            Text("Таблицы", style = MaterialTheme.typography.titleLarge)
                            Spacer(Modifier.height(8.dp))
                            stats.tables.forEachIndexed { index, (table, count) ->
                                Row(
                                    Modifier
                                        .fillMaxWidth()
                                        .padding(vertical = 3.dp),
                                    horizontalArrangement = Arrangement.SpaceBetween
                                ) {
                                    Text(table, style = MaterialTheme.typography.bodyMedium)
                                    Text(
                                        count.toString(),
                                        style = MaterialTheme.typography.bodyMedium,
                                        fontWeight = FontWeight.SemiBold
                                    )
                                }
                                if (index < stats.tables.lastIndex) Divider()
                            }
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
                        Text("Демонстрационные данные", style = MaterialTheme.typography.titleLarge)
                        Spacer(Modifier.height(6.dp))
                        Text(
                            "Восстановление заменяет текущую базу исходным набором из " +
                                "скрипта 02_seed.sql. Все внесённые изменения будут потеряны. " +
                                "При обновлении APK с новой версией БД локальная демо-копия " +
                                "обновляется автоматически из ресурсов приложения.",
                            style = MaterialTheme.typography.bodyMedium,
                            color = MaterialTheme.colorScheme.onSurfaceVariant
                        )
                        Spacer(Modifier.height(10.dp))
                        Button(
                            onClick = { confirmReset = true },
                            colors = ButtonDefaults.buttonColors(
                                containerColor = MaterialTheme.colorScheme.errorContainer,
                                contentColor = MaterialTheme.colorScheme.onErrorContainer
                            )
                        ) {
                            Icon(Icons.Default.DeleteSweep, contentDescription = null)
                            Spacer(Modifier.width(6.dp))
                            Text("Восстановить демо-данные")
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
                        Text("Справочники", style = MaterialTheme.typography.titleLarge)
                        Spacer(Modifier.height(6.dp))
                        Text(
                            "Добавление и изменение сотрудников, должностей и оборудования.",
                            style = MaterialTheme.typography.bodyMedium,
                            color = MaterialTheme.colorScheme.onSurfaceVariant
                        )
                        Spacer(Modifier.height(10.dp))
                        Button(onClick = onOpenResources) {
                            Icon(Icons.Default.Groups, contentDescription = null)
                            Spacer(Modifier.width(6.dp))
                            Text("Сотрудники и оборудование")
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
                        Text("О приложении", style = MaterialTheme.typography.titleLarge)
                        Spacer(Modifier.height(8.dp))
                        InfoRow("Назначение", "АРМ администратора аквапарка")
                        InfoRow("Версия", "1.0")
                        InfoRow("Платформа", "Android 8.0+ (minSdk 26)")
                        InfoRow("СУБД", "SQLite, локальный файл")
                        InfoRow("Интерфейс", "Jetpack Compose, Material 3")
                        InfoRow("Язык", "Kotlin")
                        Spacer(Modifier.height(8.dp))
                        Text(
                            "Курсовой проект по дисциплине «Базы данных». " +
                                "Учебный проект: персональные данные и события вымышлены.",
                            style = MaterialTheme.typography.bodyMedium,
                            color = MaterialTheme.colorScheme.onSurfaceVariant
                        )
                    }
                }
            }
        }
    }

    if (confirmReset) {
        ConfirmDialog(
            title = "Восстановить демо-данные?",
            text = "Текущие изменения будут удалены. Действие нельзя отменить.",
            confirmText = "Восстановить",
            destructive = true,
            onConfirm = viewModel::resetDemoData,
            onDismiss = { confirmReset = false }
        )
    }
}
