package ru.waterpark.admin.vm

import android.app.Application
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch
import ru.waterpark.admin.WaterparkApp
import ru.waterpark.admin.data.IncidentSort
import ru.waterpark.admin.data.IncidentSummary
import ru.waterpark.admin.data.userMessage
import java.time.LocalDate
import java.time.format.DateTimeFormatter

data class IncidentsUiState(
    val loading: Boolean = true,
    val items: List<IncidentSummary> = emptyList(),
    val search: String = "",
    val status: String? = null,
    val minCriticality: Int? = null,
    val sort: IncidentSort = IncidentSort.NEWEST,
    val from: LocalDate = LocalDate.now().minusDays(29),
    val to: LocalDate = LocalDate.now(),
    val periodError: String? = null,
    val error: String? = null
)

class IncidentsViewModel(application: Application) : AndroidViewModel(application) {

    private val repository = (application as WaterparkApp).repository
    private val _state = MutableStateFlow(IncidentsUiState())
    val state: StateFlow<IncidentsUiState> = _state.asStateFlow()

    private var searchJob: Job? = null

    init {
        refresh()
    }

    fun refresh() {
        _state.update { it.copy(loading = true, error = null) }
        viewModelScope.launch(Dispatchers.IO) {
            try {
                val snapshot = _state.value
                val from = snapshot.from.atStartOfDay().format(DB)
                val to = snapshot.to.plusDays(1).atStartOfDay().format(DB)
                val items = repository.incidents(
                    status = snapshot.status,
                    minCriticality = snapshot.minCriticality,
                    search = snapshot.search,
                    sort = snapshot.sort,
                    from = from,
                    to = to
                )
                _state.update { it.copy(loading = false, items = items, error = null) }
            } catch (e: Exception) {
                _state.update {
                    it.copy(loading = false, error = e.userMessage("Не удалось загрузить происшествия"))
                }
            }
        }
    }

    fun setSearch(value: String) {
        _state.update { it.copy(search = value) }
        searchJob?.cancel()
        searchJob = viewModelScope.launch {
            delay(300)
            refresh()
        }
    }

    fun setStatus(value: String?) {
        _state.update { it.copy(status = value) }
        refresh()
    }

    fun setCriticality(value: Int?) {
        _state.update { it.copy(minCriticality = value) }
        refresh()
    }

    fun setSort(value: IncidentSort) {
        _state.update { it.copy(sort = value) }
        refresh()
    }

    fun setPeriod(from: LocalDate, to: LocalDate) {
        if (from > to) {
            _state.update {
                it.copy(
                    from = from,
                    to = to,
                    periodError = "Дата начала не может быть позже даты окончания."
                )
            }
            return
        }
        _state.update { it.copy(from = from, to = to, periodError = null) }
        refresh()
    }

    fun resetFilters() {
        val today = LocalDate.now()
        _state.update {
            it.copy(
                search = "",
                status = null,
                minCriticality = null,
                sort = IncidentSort.NEWEST,
                from = today.minusDays(29),
                to = today,
                periodError = null
            )
        }
        refresh()
    }

    fun createIncident(
        zoneId: Long,
        typeId: Long,
        equipmentId: Long?,
        criticality: Int,
        description: String,
        onSuccess: (Long) -> Unit,
        onError: (String) -> Unit
    ) {
        viewModelScope.launch(Dispatchers.IO) {
            try {
                val id = repository.createIncident(
                    zoneId, typeId, equipmentId, criticality, description
                )
                kotlinx.coroutines.withContext(Dispatchers.Main) { onSuccess(id) }
            } catch (e: Exception) {
                kotlinx.coroutines.withContext(Dispatchers.Main) {
                    onError(e.userMessage("Не удалось создать происшествие"))
                }
            }
        }
    }

    companion object {
        private val DB = DateTimeFormatter.ofPattern("yyyy-MM-dd HH:mm:ss")
    }
}
