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
import ru.waterpark.admin.data.IncidentDetails
import ru.waterpark.admin.data.IncidentEvent
import ru.waterpark.admin.data.userMessage

data class IncidentDetailUiState(
    val loading: Boolean = true,
    val incident: IncidentDetails? = null,
    val events: List<IncidentEvent> = emptyList(),
    val error: String? = null,
    val message: String? = null,
    val busy: Boolean = false
)

class IncidentDetailViewModel(application: Application) : AndroidViewModel(application) {

    private val repository = (application as WaterparkApp).repository
    private val _state = MutableStateFlow(IncidentDetailUiState())
    val state: StateFlow<IncidentDetailUiState> = _state.asStateFlow()

    private var currentId: Long = -1

    fun load(id: Long, silent: Boolean = false) {
        currentId = id
        if (!silent) _state.update { it.copy(loading = true, error = null) }
        viewModelScope.launch(Dispatchers.IO) {
            try {
                val incident = repository.incident(id)
                val events = repository.events(id)
                _state.update {
                    it.copy(
                        loading = false,
                        incident = incident,
                        events = events,
                        error = if (incident == null) "Происшествие не найдено" else null
                    )
                }
            } catch (e: Exception) {
                _state.update {
                    it.copy(loading = false, error = e.userMessage("Не удалось загрузить происшествие"))
                }
            }
        }
    }

    fun take() = action("Происшествие взято в работу") { repository.takeIncident(currentId) }

    fun resolve(text: String) = action("Решение зафиксировано") {
        repository.resolveIncident(currentId, text)
    }

    fun close() = action("Происшествие закрыто") { repository.closeIncident(currentId) }

    fun reopen(reason: String) = action("Происшествие возвращено в работу") {
        repository.reopenIncident(currentId, reason)
    }

    fun comment(text: String) = action("Комментарий добавлен") {
        repository.addComment(currentId, text)
    }

    private fun action(successMessage: String, block: suspend () -> Unit) {
        if (_state.value.busy) return
        _state.update { it.copy(busy = true, message = null) }
        viewModelScope.launch(Dispatchers.IO) {
            try {
                block()
                withContext(Dispatchers.Main) {
                    _state.update { it.copy(busy = false, message = successMessage) }
                    load(currentId, silent = true)
                }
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
