package ru.waterpark.admin

import android.graphics.Bitmap
import androidx.activity.ComponentActivity
import androidx.compose.ui.graphics.asAndroidBitmap
import androidx.compose.ui.test.captureToImage
import androidx.compose.ui.test.junit4.createAndroidComposeRule
import androidx.compose.ui.test.onRoot
import androidx.test.core.app.ApplicationProvider
import org.junit.Assert.assertTrue
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config
import org.robolectric.annotation.GraphicsMode
import org.robolectric.annotation.SQLiteMode
import ru.waterpark.admin.data.DatabaseManager
import ru.waterpark.admin.data.IncidentSort
import ru.waterpark.admin.data.WaterparkRepository
import ru.waterpark.admin.ui.screens.CreateIncidentScreen
import ru.waterpark.admin.ui.screens.DashboardScreen
import ru.waterpark.admin.ui.screens.IncidentDetailScreen
import ru.waterpark.admin.ui.screens.IncidentsScreen
import ru.waterpark.admin.ui.screens.ReportsScreen
import ru.waterpark.admin.ui.screens.SettingsScreen
import ru.waterpark.admin.ui.screens.ShiftsScreen
import ru.waterpark.admin.ui.screens.ZonesScreen
import ru.waterpark.admin.ui.theme.WaterparkTheme
import ru.waterpark.admin.vm.CreateIncidentViewModel
import ru.waterpark.admin.vm.DashboardViewModel
import ru.waterpark.admin.vm.IncidentDetailViewModel
import ru.waterpark.admin.vm.IncidentsViewModel
import ru.waterpark.admin.vm.ReportTab
import ru.waterpark.admin.vm.ReportsViewModel
import ru.waterpark.admin.vm.SettingsViewModel
import ru.waterpark.admin.vm.ShiftsViewModel
import ru.waterpark.admin.vm.ZonesViewModel
import java.io.File
import java.io.FileOutputStream

/**
 * Рендеринг экранов приложения в PNG на JVM (Robolectric native graphics).
 *
 * Используется как UI-smoke-тест: каждый экран должен построиться без ошибок
 * на реальных данных демонстрационной БД. Результаты сохраняются в
 * build/screenshots и затем включаются в пояснительную записку.
 */
@RunWith(RobolectricTestRunner::class)
@Config(sdk = [34], qualifiers = "w411dp-h891dp-xxhdpi")
@GraphicsMode(GraphicsMode.Mode.NATIVE)
@SQLiteMode(SQLiteMode.Mode.NATIVE)
class ScreenshotTest {

    @get:Rule
    val composeRule = createAndroidComposeRule<ComponentActivity>()

    private val application: WaterparkApp =
        ApplicationProvider.getApplicationContext()

    private lateinit var manager: DatabaseManager
    private lateinit var repository: WaterparkRepository

    private fun prepareDatabase() {
        manager = application.databaseManager
        manager.resetDemoData()
        repository = application.repository
    }

    private fun capture(name: String) {
        composeRule.waitForIdle()
        val view = composeRule.activity.window.decorView
        assertTrue("View не разложен: ${view.width}x${view.height}", view.width > 0 && view.height > 0)
        val bitmap = Bitmap.createBitmap(view.width, view.height, Bitmap.Config.ARGB_8888)
        view.draw(android.graphics.Canvas(bitmap))
        val dir = File("build/screenshots").apply { mkdirs() }
        val file = File(dir, "$name.png")
        FileOutputStream(file).use { out ->
            bitmap.compress(Bitmap.CompressFormat.PNG, 100, out)
        }
        assertTrue("Скриншот не создан: $file", file.length() > 10_000)
    }

    private fun waitFor(
        description: String,
        debug: () -> Any? = { null },
        condition: () -> Boolean
    ) {
        try {
            composeRule.waitUntil(timeoutMillis = 15_000, condition = condition)
        } catch (e: androidx.compose.ui.test.ComposeTimeoutException) {
            throw AssertionError("$description (состояние: ${debug()})", e)
        }
        composeRule.waitForIdle()
        assertTrue(description, condition())
    }

    @Test
    fun dashboardScreen() {
        prepareDatabase()
        val vm = DashboardViewModel(application)
        composeRule.setContent {
            WaterparkTheme {
                DashboardScreen(
                    onCreateIncident = {},
                    onIncidentClick = {},
                    onOpenIncidents = {},
                    onOpenReports = {},
                    onOpenSettings = {},
                    viewModel = vm
                )
            }
        }
        waitFor(
            "Дашборд не загрузился",
            debug = { vm.state.value }
        ) { !vm.state.value.loading && vm.state.value.stats != null }
        capture("01_dashboard")
    }

    @Test
    fun incidentsScreen() {
        prepareDatabase()
        val vm = IncidentsViewModel(application)
        composeRule.setContent {
            WaterparkTheme {
                IncidentsScreen(
                    onCreateIncident = {},
                    onIncidentClick = {},
                    viewModel = vm
                )
            }
        }
        waitFor("Список происшествий не загрузился") {
            !vm.state.value.loading && vm.state.value.items.isNotEmpty()
        }
        vm.setStatus("new")
        composeRule.waitForIdle()
        capture("02_incidents")
    }

    @Test
    fun incidentDetailScreen() {
        prepareDatabase()
        val target = repository.incidents(sort = IncidentSort.NEWEST)
            .first { it.status == "resolved" }
        val vm = IncidentDetailViewModel(application)
        composeRule.setContent {
            WaterparkTheme {
                IncidentDetailScreen(
                    incidentId = target.id,
                    onBack = {},
                    viewModel = vm
                )
            }
        }
        waitFor("Карточка происшествия не загрузилась") {
            !vm.state.value.loading && vm.state.value.incident != null
        }
        capture("03_incident_detail")
    }

    @Test
    fun createIncidentScreen() {
        prepareDatabase()
        val vm = CreateIncidentViewModel(application)
        composeRule.setContent {
            WaterparkTheme {
                CreateIncidentScreen(
                    onBack = {},
                    onCreated = {},
                    viewModel = vm
                )
            }
        }
        waitFor("Форма регистрации не загрузилась") {
            !vm.state.value.loading && vm.state.value.zones.isNotEmpty()
        }
        capture("04_create_incident")
    }

    @Test
    fun zonesScreen() {
        prepareDatabase()
        val vm = ZonesViewModel(application)
        composeRule.setContent {
            WaterparkTheme { ZonesScreen(viewModel = vm) }
        }
        waitFor("Зоны не загрузились") {
            !vm.state.value.loading && vm.state.value.zones.isNotEmpty()
        }
        capture("05_zones")
    }

    @Test
    fun shiftsScreen() {
        prepareDatabase()
        val vm = ShiftsViewModel(application)
        composeRule.setContent {
            WaterparkTheme { ShiftsScreen(viewModel = vm) }
        }
        waitFor("Смены не загрузились") {
            !vm.state.value.loading && vm.state.value.shifts.isNotEmpty()
        }
        capture("06_shifts")
    }

    @Test
    fun reportsScreens() {
        prepareDatabase()
        val vm = ReportsViewModel(application)
        composeRule.setContent {
            WaterparkTheme { ReportsScreen(viewModel = vm) }
        }
        waitFor("Оперативный отчёт не построился") {
            !vm.state.value.loading && vm.state.value.report != null
        }
        capture("07_report_operational")

        vm.selectTab(ReportTab.SUMMARY)
        waitFor("Сводный отчёт не построился") {
            !vm.state.value.loading && vm.state.value.report != null &&
                vm.state.value.tab == ReportTab.SUMMARY
        }
        capture("08_report_summary")

        vm.selectTab(ReportTab.PROBLEMS)
        waitFor("Проблемный отчёт не построился") {
            !vm.state.value.loading && vm.state.value.report != null &&
                vm.state.value.tab == ReportTab.PROBLEMS
        }
        capture("09_report_problems")
    }

    @Test
    fun settingsScreen() {
        prepareDatabase()
        val vm = SettingsViewModel(application)
        composeRule.setContent {
            WaterparkTheme {
                SettingsScreen(onBack = {}, viewModel = vm)
            }
        }
        waitFor("Настройки не загрузились") {
            !vm.state.value.loading && vm.state.value.stats != null
        }
        capture("10_settings")
    }
}
