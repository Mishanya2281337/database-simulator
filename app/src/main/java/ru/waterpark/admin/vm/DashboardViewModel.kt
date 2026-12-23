package ru.waterpark.admin.vm

import android.app.Application
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch
import ru.waterpark.admin.WaterparkApp
import ru.waterpark.admin.data.DashboardStats
import ru.waterpark.admin.data.IncidentSummary
import ru.waterpark.admin.data.userMessage

data class DashboardUiState(
    val loading: Boolean = true,
    val stats: DashboardStats? = null,
    val recent: List<IncidentSummary> = emptyList(),
    val adminName: String = "",
    val adminSubtitle: String = "",
    val error: String? = null
)

class DashboardViewModel(application: Application) : AndroidViewModel(application) {

    private val repository = (application as WaterparkApp).repository
    private val _state = MutableStateFlow(DashboardUiState())
    val state: StateFlow<DashboardUiState> = _state.asStateFlow()

    init {
        refresh()
    }

    fun refresh() {
        _state.update { it.copy(loading = true, error = null) }
        viewModelScope.launch(Dispatchers.IO) {
            try {
                val stats = repository.dashboardStats()
                val recent = repository.recentIncidents()
                val admin = repository.currentAdmin()
                val shift = repository.currentShiftLabel(admin.id)
                _state.update {
                    it.copy(
                        loading = false,
                        stats = stats,
                        recent = recent,
                        adminName = admin.fullName,
                        adminSubtitle = if (shift != null) {
                            "${admin.position} · смена $shift"
                        } else {
                            "${admin.position} · смена не назначена"
                        },
                        error = null
                    )
                }
            } catch (e: Exception) {
                _state.update {
                    it.copy(loading = false, error = e.userMessage("Не удалось загрузить данные"))
                }
            }
        }
    }
}
