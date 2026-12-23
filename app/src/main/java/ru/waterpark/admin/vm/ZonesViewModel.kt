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
import kotlinx.coroutines.withContext
import ru.waterpark.admin.WaterparkApp
import ru.waterpark.admin.data.Zone
import ru.waterpark.admin.data.userMessage

data class ZonesUiState(
    val loading: Boolean = true,
    val zones: List<Zone> = emptyList(),
    val search: String = "",
    val type: String? = null,
    val error: String? = null,
    val message: String? = null,
    val busy: Boolean = false
)

class ZonesViewModel(application: Application) : AndroidViewModel(application) {

    private val repository = (application as WaterparkApp).repository
    private val _state = MutableStateFlow(ZonesUiState())
    val state: StateFlow<ZonesUiState> = _state.asStateFlow()

    init {
        refresh()
    }

    fun refresh() {
        _state.update { it.copy(loading = true, error = null) }
        viewModelScope.launch(Dispatchers.IO) {
            try {
                val snapshot = _state.value
                val zones = repository.zones(snapshot.type, snapshot.search)
                _state.update { it.copy(loading = false, zones = zones, error = null) }
            } catch (e: Exception) {
                _state.update {
                    it.copy(loading = false, error = e.userMessage("Не удалось загрузить зоны"))
                }
            }
        }
    }

    fun setSearch(value: String) {
        _state.update { it.copy(search = value) }
        refresh()
    }

    fun setType(value: String?) {
        _state.update { it.copy(type = value) }
        refresh()
    }

    fun update(
        id: Long,
        name: String,
        type: String,
        capacity: Int,
        area: Double,
        status: String
    ) = action("Зона сохранена") {
        repository.updateZone(id, name, type, capacity, area, status)
    }

    fun add(name: String, type: String, capacity: Int, area: Double) = action("Зона добавлена") {
        repository.addZone(name, type, capacity, area)
        Unit
    }

    fun delete(id: Long) = action("Зона удалена") {
        repository.deleteZone(id)
    }

    fun resetFilters() {
        _state.update { it.copy(search = "", type = null) }
        refresh()
    }

    private fun action(success: String, block: suspend () -> Unit) {
        if (_state.value.busy) return
        _state.update { it.copy(busy = true) }
        viewModelScope.launch(Dispatchers.IO) {
            try {
                block()
                withContext(Dispatchers.Main) {
                    _state.update { it.copy(busy = false, message = success) }
                }
                val snapshot = _state.value
                val zones = repository.zones(snapshot.type, snapshot.search)
                _state.update { it.copy(loading = false, zones = zones) }
            } catch (e: Exception) {
                withContext(Dispatchers.Main) {
                    _state.update {
                        it.copy(busy = false, message = e.userMessage("Операция не выполнена"))
                    }
                }
            }
        }
    }

    fun consumeMessage() {
        _state.update { it.copy(message = null) }
    }
}
