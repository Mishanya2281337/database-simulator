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
import ru.waterpark.admin.data.IncidentType
import ru.waterpark.admin.data.Zone
import ru.waterpark.admin.data.userMessage

data class CreateIncidentUiState(
    val loading: Boolean = true,
    val saving: Boolean = false,
    val zones: List<Zone> = emptyList(),
    val types: List<IncidentType> = emptyList(),
    val equipment: List<Equipment> = emptyList(),
    val adminId: Long = 0,
    val adminName: String = "",
    val error: String? = null
)

class CreateIncidentViewModel(application: Application) : AndroidViewModel(application) {

    private val repository = (application as WaterparkApp).repository
    private val _state = MutableStateFlow(CreateIncidentUiState())
    val state: StateFlow<CreateIncidentUiState> = _state.asStateFlow()

    init {
        viewModelScope.launch(Dispatchers.IO) {
            try {
                val zones = repository.zones()
                val types = repository.incidentTypes()
                val admin = repository.currentAdmin()
                _state.update {
                    it.copy(
                        loading = false,
                        zones = zones,
                        types = types,
                        adminId = admin.id,
                        adminName = admin.fullName
                    )
                }
            } catch (e: Exception) {
                _state.update {
                    it.copy(loading = false, error = e.userMessage("Не удалось загрузить данные"))
                }
            }
        }
    }

    fun loadEquipment(zoneId: Long?) {
        if (zoneId == null) {
            _state.update { it.copy(equipment = emptyList()) }
            return
        }
        viewModelScope.launch(Dispatchers.IO) {
            val equipment = runCatching { repository.equipmentForZone(zoneId) }
                .getOrDefault(emptyList())
            _state.update { it.copy(equipment = equipment) }
        }
    }

    fun create(
        zoneId: Long,
        typeId: Long,
        equipmentId: Long?,
        criticality: Int,
        description: String,
        onSuccess: (Long) -> Unit,
        onError: (String) -> Unit
    ) {
        if (_state.value.saving) return
        _state.update { it.copy(saving = true, error = null) }
        viewModelScope.launch(Dispatchers.IO) {
            try {
                val id = repository.createIncident(
                    zoneId, typeId, equipmentId, criticality, description,
                    reportedBy = _state.value.adminId
                )
                withContext(Dispatchers.Main) {
                    _state.update { it.copy(saving = false, error = null) }
                    onSuccess(id)
                }
            } catch (e: Exception) {
                val message = e.userMessage("Не удалось зарегистрировать происшествие")
                withContext(Dispatchers.Main) {
                    _state.update { it.copy(saving = false, error = message) }
                    onError(message)
                }
            }
        }
    }
}
