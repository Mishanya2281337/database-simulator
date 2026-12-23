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
import ru.waterpark.admin.data.Shift
import ru.waterpark.admin.data.Staff
import ru.waterpark.admin.data.Zone
import ru.waterpark.admin.data.userMessage
import ru.waterpark.admin.util.Formats
import java.time.LocalDate
import java.time.LocalTime
import java.time.format.DateTimeFormatter

data class ShiftsUiState(
    val loading: Boolean = true,
    val anchor: LocalDate = LocalDate.now(),
    val shifts: List<Shift> = emptyList(),
    val staff: List<Staff> = emptyList(),
    val zones: List<Zone> = emptyList(),
    val error: String? = null,
    val message: String? = null,
    val saveError: String? = null,
    val busy: Boolean = false
)

class ShiftsViewModel(application: Application) : AndroidViewModel(application) {

    private val repository = (application as WaterparkApp).repository
    private val _state = MutableStateFlow(ShiftsUiState())
    val state: StateFlow<ShiftsUiState> = _state.asStateFlow()

    init {
        refresh()
    }

    fun refresh() {
        _state.update { it.copy(loading = true, error = null) }
        viewModelScope.launch(Dispatchers.IO) {
            try {
                val anchor = _state.value.anchor
                val from = anchor.atStartOfDay()
                val to = anchor.plusDays(WEEK_DAYS).atStartOfDay()
                val shifts = repository.shifts(
                    from.format(DB),
                    to.format(DB)
                )
                val staff = repository.staff()
                val zones = repository.zones()
                _state.update {
                    it.copy(
                        loading = false,
                        shifts = shifts,
                        staff = staff,
                        zones = zones,
                        error = null
                    )
                }
            } catch (e: Exception) {
                _state.update {
                    it.copy(loading = false, error = e.userMessage("Не удалось загрузить смены"))
                }
            }
        }
    }

    fun shiftWeek(days: Long) {
        _state.update { it.copy(anchor = it.anchor.plusDays(days)) }
        refresh()
    }

    fun addShift(
        staffId: Long,
        zoneId: Long,
        date: LocalDate,
        time: LocalTime,
        hours: Int,
        onSuccess: () -> Unit
    ) {
        if (_state.value.busy) return
        _state.update { it.copy(busy = true, saveError = null) }
        viewModelScope.launch(Dispatchers.IO) {
            try {
                repository.addShift(staffId, zoneId, date.atTime(time), hours)
                val anchor = _state.value.anchor
                val shifts = repository.shifts(
                    anchor.atStartOfDay().format(DB),
                    anchor.plusDays(WEEK_DAYS).atStartOfDay().format(DB)
                )
                val staff = repository.staff()
                val zones = repository.zones()
                withContext(Dispatchers.Main) {
                    _state.update {
                        it.copy(
                            busy = false,
                            saveError = null,
                            shifts = shifts,
                            staff = staff,
                            zones = zones,
                            message = "Смена назначена"
                        )
                    }
                    onSuccess()
                }
            } catch (e: Exception) {
                withContext(Dispatchers.Main) {
                    _state.update {
                        it.copy(
                            busy = false,
                            saveError = e.userMessage("Не удалось назначить смену")
                        )
                    }
                }
            }
        }
    }

    fun clearSaveError() {
        _state.update { it.copy(saveError = null) }
    }

    fun deleteShift(id: Long) = action("Смена отменена") {
        repository.deleteShift(id)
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
                val anchor = _state.value.anchor
                val shifts = repository.shifts(
                    anchor.atStartOfDay().format(DB),
                    anchor.plusDays(WEEK_DAYS).atStartOfDay().format(DB)
                )
                _state.update { it.copy(shifts = shifts) }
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

    companion object {
        const val WEEK_DAYS = 7L
        private val DB = DateTimeFormatter.ofPattern("yyyy-MM-dd HH:mm:ss")

        fun shiftEnd(start: LocalTime, hours: Int): String =
            start.plusHours(hours.toLong()).format(DateTimeFormatter.ofPattern("HH:mm"))
    }
}
