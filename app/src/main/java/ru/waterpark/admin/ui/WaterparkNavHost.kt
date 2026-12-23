package ru.waterpark.admin.ui

import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Assessment
import androidx.compose.material.icons.filled.CalendarMonth
import androidx.compose.material.icons.filled.Home
import androidx.compose.material.icons.filled.NotificationsActive
import androidx.compose.material.icons.filled.Pool
import androidx.compose.material3.Icon
import androidx.compose.material3.NavigationBar
import androidx.compose.material3.NavigationBarItem
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.navigation.NavGraph.Companion.findStartDestination
import androidx.navigation.compose.NavHost
import androidx.navigation.compose.composable
import androidx.navigation.compose.currentBackStackEntryAsState
import androidx.navigation.compose.rememberNavController
import ru.waterpark.admin.ui.screens.CreateIncidentScreen
import ru.waterpark.admin.ui.screens.DashboardScreen
import ru.waterpark.admin.ui.screens.IncidentDetailScreen
import ru.waterpark.admin.ui.screens.IncidentsScreen
import ru.waterpark.admin.ui.screens.ReportsScreen
import ru.waterpark.admin.ui.screens.ResourcesScreen
import ru.waterpark.admin.ui.screens.SettingsScreen
import ru.waterpark.admin.ui.screens.ShiftsScreen
import ru.waterpark.admin.ui.screens.ZonesScreen

private data class BottomItem(
    val route: String,
    val label: String,
    val icon: ImageVector
)

private val bottomItems = listOf(
    BottomItem("dashboard", "Главная", Icons.Default.Home),
    BottomItem("incidents", "События", Icons.Default.NotificationsActive),
    BottomItem("zones", "Зоны", Icons.Default.Pool),
    BottomItem("shifts", "Смены", Icons.Default.CalendarMonth),
    BottomItem("reports", "Отчёты", Icons.Default.Assessment)
)

@Composable
fun WaterparkNavHost() {
    val navController = rememberNavController()
    val backStackEntry by navController.currentBackStackEntryAsState()
    val route = backStackEntry?.destination?.route
    val showBottomBar = route == null || bottomItems.any { it.route == route }

    Column(Modifier.fillMaxSize()) {
        NavHost(
            navController = navController,
            startDestination = "dashboard",
            modifier = Modifier.weight(1f)
        ) {
            composable("dashboard") {
                DashboardScreen(
                    onCreateIncident = { navController.navigate("create") },
                    onIncidentClick = { id -> navController.navigate("incident/$id") },
                    onOpenIncidents = { navigateTab(navController, "incidents") },
                    onOpenReports = { navigateTab(navController, "reports") },
                    onOpenSettings = { navController.navigate("settings") }
                )
            }
            composable("incidents") {
                IncidentsScreen(
                    onCreateIncident = { navController.navigate("create") },
                    onIncidentClick = { id -> navController.navigate("incident/$id") }
                )
            }
            composable("zones") { ZonesScreen() }
            composable("shifts") { ShiftsScreen() }
            composable("reports") { ReportsScreen() }
            composable("settings") {
                SettingsScreen(
                    onBack = { navController.popBackStack() },
                    onOpenResources = { navController.navigate("resources") }
                )
            }
            composable("resources") {
                ResourcesScreen(onBack = { navController.popBackStack() })
            }
            composable(
                "incident/{id}",
                arguments = listOf(
                    androidx.navigation.navArgument("id") { type = androidx.navigation.NavType.LongType }
                )
            ) { entry ->
                val id = entry.arguments?.getLong("id") ?: 0L
                IncidentDetailScreen(
                    incidentId = id,
                    onBack = { navController.popBackStack() }
                )
            }
            composable("create") {
                CreateIncidentScreen(
                    onBack = { navController.popBackStack() },
                    onCreated = { id ->
                        navController.popBackStack()
                        navController.navigate("incident/$id")
                    }
                )
            }
        }

        if (showBottomBar) {
            NavigationBar {
                bottomItems.forEach { item ->
                    NavigationBarItem(
                        selected = route == item.route,
                        onClick = { navigateTab(navController, item.route) },
                        icon = { Icon(item.icon, contentDescription = item.label) },
                        label = { Text(item.label) }
                    )
                }
            }
        }
    }
}

private fun navigateTab(navController: androidx.navigation.NavHostController, route: String) {
    navController.navigate(route) {
        popUpTo(navController.graph.findStartDestination().id) { saveState = true }
        launchSingleTop = true
        restoreState = true
    }
}
