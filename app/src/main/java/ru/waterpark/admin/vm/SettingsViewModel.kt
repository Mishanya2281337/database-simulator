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
import ru.waterpark.admin.data.DbStats
import ru.waterpark.admin.data.userMessage

data class SettingsUiState(
    val loading: Boolean = true,
    val stats: DbStats? = null,
    val error: String? = null,
    val message: String? = null
)

class SettingsViewModel(application: Application) : AndroidViewModel(application) {

    private val repository = (application as WaterparkApp).repository
    private val _state = MutableStateFlow(SettingsUiState())
    val state: StateFlow<SettingsUiState> = _state.asStateFlow()

    init {
        refresh()
    }

    fun refresh() {
        _state.update { it.copy(loading = true, error = null) }
        viewModelScope.launch(Dispatchers.IO) {
            try {
                val stats = repository.dbStats()
                _state.update { it.copy(loading = false, stats = stats, error = null) }
            } catch (e: Exception) {
                _state.update {
                    it.copy(loading = false, error = e.userMessage("Не удалось загрузить сведения о БД"))
                }
            }
        }
    }

    fun resetDemoData() {
        _state.update { it.copy(loading = true) }
        viewModelScope.launch(Dispatchers.IO) {
            try {
                repository.resetDemoData()
                val stats = repository.dbStats()
                withContext(Dispatchers.Main) {
                    _state.update {
                        it.copy(
                            loading = false,
                            stats = stats,
                            message = "Демонстрационные данные восстановлены"
                        )
                    }
                }
            } catch (e: Exception) {
                withContext(Dispatchers.Main) {
                    _state.update {
                        it.copy(
                            loading = false,
                            message = e.userMessage("Не удалось восстановить данные")
                        )
                    }
                }
            }
        }
    }

    fun consumeMessage() {
        _state.update { it.copy(message = null) }
    }
}
