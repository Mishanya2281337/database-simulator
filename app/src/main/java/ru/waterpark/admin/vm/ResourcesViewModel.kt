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
import ru.waterpark.admin.data.Equipment
import ru.waterpark.admin.data.Position
import ru.waterpark.admin.data.Staff
import ru.waterpark.admin.data.Zone
import ru.waterpark.admin.data.userMessage

data class ResourcesUiState(
    val loading: Boolean = true,
    val staff: List<Staff> = emptyList(),
    val positions: List<Position> = emptyList(),
    val equipment: List<Equipment> = emptyList(),
    val zones: List<Zone> = emptyList(),
    val busy: Boolean = false,
    val error: String? = null,
    val message: String? = null
)

class ResourcesViewModel(application: Application) : AndroidViewModel(application) {

    private val repository = (application as WaterparkApp).repository
    private val _state = MutableStateFlow(ResourcesUiState())
    val state: StateFlow<ResourcesUiState> = _state.asStateFlow()

    init {
        refresh()
    }

    fun refresh() {
        _state.update { it.copy(loading = true, error = null) }
        viewModelScope.launch(Dispatchers.IO) {
            try {
                val staff = repository.staff()
                val positions = repository.positions()
                val equipment = repository.equipmentList()
                val zones = repository.zones()
                _state.update {
                    it.copy(
                        loading = false,
                        staff = staff,
                        positions = positions,
                        equipment = equipment,
                        zones = zones,
                        error = null
                    )
                }
            } catch (e: Exception) {
                _state.update {
                    it.copy(loading = false, error = e.userMessage("Не удалось загрузить справочники"))
                }
            }
        }
    }

    fun addStaff(
        fullName: String,
        positionId: Long,
        phone: String,
        hiredAt: String,
        isActive: Boolean,
        onSuccess: () -> Unit,
        onError: (String) -> Unit
    ) = save("Сотрудник добавлен", onSuccess, onError) {
        repository.addStaff(fullName, positionId, phone, hiredAt, isActive)
        Unit
    }

    fun updateStaff(
        id: Long,
        fullName: String,
        positionId: Long,
        phone: String,
        hiredAt: String,
        isActive: Boolean,
        onSuccess: () -> Unit,
        onError: (String) -> Unit
    ) = save("Сотрудник сохранён", onSuccess, onError) {
        repository.updateStaff(id, fullName, positionId, phone, hiredAt, isActive)
    }

    fun addEquipment(
        code: String,
        zoneId: Long,
        kind: String,
        installedAt: String,
        status: String,
        onSuccess: () -> Unit,
        onError: (String) -> Unit
    ) = save("Оборудование добавлено", onSuccess, onError) {
        repository.addEquipment(code, zoneId, kind, installedAt, status)
        Unit
    }

    fun updateEquipment(
        id: Long,
        code: String,
        zoneId: Long,
        kind: String,
        installedAt: String,
        status: String,
        onSuccess: () -> Unit,
        onError: (String) -> Unit
    ) = save("Оборудование сохранено", onSuccess, onError) {
        repository.updateEquipment(id, code, zoneId, kind, installedAt, status)
    }

    private fun save(
        success: String,
        onSuccess: () -> Unit,
        onError: (String) -> Unit,
        block: suspend () -> Unit
    ) {
        if (_state.value.busy) return
        _state.update { it.copy(busy = true) }
        viewModelScope.launch(Dispatchers.IO) {
            try {
                block()
                val staff = repository.staff()
                val equipment = repository.equipmentList()
                withContext(Dispatchers.Main) {
                    _state.update {
                        it.copy(
                            busy = false,
                            staff = staff,
                            equipment = equipment,
                            message = success
                        )
                    }
                    onSuccess()
                }
            } catch (e: Exception) {
                val message = e.userMessage("Не удалось сохранить изменения")
                withContext(Dispatchers.Main) {
                    _state.update { it.copy(busy = false) }
                    onError(message)
                }
            }
        }
    }

    fun consumeMessage() {
        _state.update { it.copy(message = null) }
    }
}
