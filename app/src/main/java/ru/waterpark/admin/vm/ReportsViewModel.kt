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
import ru.waterpark.admin.data.ReportData
import ru.waterpark.admin.util.Formats
import java.time.LocalDate
import java.time.format.DateTimeFormatter

enum class ReportTab(val title: String) {
    OPERATIONAL("Оперативный"),
    SUMMARY("Сводный"),
    PROBLEMS("Проблемный")
}

data class ReportsUiState(
    val loading: Boolean = true,
    val tab: ReportTab = ReportTab.OPERATIONAL,
    val minCriticality: Int? = null,
    val thresholdMinutes: Int = 120,
    val from: LocalDate = LocalDate.now().minusDays(29),
    val to: LocalDate = LocalDate.now(),
    val report: ReportData? = null,
    val error: String? = null
)

class ReportsViewModel(application: Application) : AndroidViewModel(application) {

    private val repository = (application as WaterparkApp).repository
    private val _state = MutableStateFlow(ReportsUiState())
    val state: StateFlow<ReportsUiState> = _state.asStateFlow()

    init {
        generate()
    }

    fun selectTab(tab: ReportTab) {
        _state.update { it.copy(tab = tab) }
        generate()
    }

    fun setPeriod(from: LocalDate, to: LocalDate) {
        if (from > to) return
        _state.update { it.copy(from = from, to = to) }
        if (_state.value.tab == ReportTab.SUMMARY) generate()
    }

    fun setMinCriticality(value: Int?) {
        _state.update { it.copy(minCriticality = value) }
        generate()
    }

    fun setThreshold(value: Int) {
        _state.update { it.copy(thresholdMinutes = value.coerceIn(15, 1440)) }
    }

    fun generate() {
        _state.update { it.copy(loading = true, error = null) }
        val snapshot = _state.value
        viewModelScope.launch(Dispatchers.IO) {
            try {
                val report = when (snapshot.tab) {
                    ReportTab.OPERATIONAL -> repository.reportOperational(snapshot.minCriticality)
                    ReportTab.SUMMARY -> repository.reportSummary(
                        snapshot.from.atStartOfDay().format(DB),
                        snapshot.to.plusDays(1).atStartOfDay().format(DB)
                    )
                    ReportTab.PROBLEMS -> repository.reportProblems(snapshot.thresholdMinutes)
                }
                _state.update { it.copy(loading = false, report = report, error = null) }
            } catch (e: Exception) {
                _state.update {
                    it.copy(loading = false, error = e.message ?: "Не удалось построить отчёт")
                }
            }
        }
    }

    companion object {
        private val DB = DateTimeFormatter.ofPattern("yyyy-MM-dd HH:mm:ss")
    }
}
