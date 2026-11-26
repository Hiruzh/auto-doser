"""System and pump status sensors."""

from typing import ClassVar

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import AutoDoserEntry
from .api import Pump
from .entity import DoserEntity, add_pump_entities


async def async_setup_entry(
    hass: HomeAssistant, entry: AutoDoserEntry, async_add_entities: AddEntitiesCallback
) -> None:
    """Add status sensors for the doser and its pumps."""
    async_add_entities([SystemStatus(entry)])
    add_pump_entities(entry, async_add_entities, lambda pump: PumpStatus(entry, pump))


class SystemStatus(DoserEntity, SensorEntity):
    """Expose the status reported by the doser itself."""

    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options: ClassVar[list[str]] = [
        "starting",
        "idle",
        "dosing",
        "calibrating",
        "fault",
        "emergency_stopped",
    ]

    def __init__(self, entry: AutoDoserEntry) -> None:
        super().__init__(entry, "status", "System status")

    @property
    def native_value(self) -> str | None:
        """Return the current system status."""
        state = self.coordinator.data.state.lower()
        return state if state in self._attr_options else None


class PumpStatus(DoserEntity, SensorEntity):
    """Report configuration readiness separately from the system activity."""

    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options: ClassVar[list[str]] = ["disabled", "uncalibrated", "ready"]

    def __init__(self, entry: AutoDoserEntry, pump: Pump) -> None:
        super().__init__(entry, "readiness", "Pump readiness", pump)
        self._pump_id = pump.id

    @property
    def native_value(self) -> str | None:
        """Return whether the pump is enabled and calibrated."""
        pump = self.coordinator.data.pumps.get(self._pump_id)
        if pump is None:
            return None
        if not pump.is_active:
            return "disabled"
        return "ready" if pump.calibration_ml_per_second else "uncalibrated"

    @property
    def extra_state_attributes(self) -> dict | None:
        """Include the pump ID and calibration for dashboard and scripts."""
        pump = self.coordinator.data.pumps.get(self._pump_id)
        if pump is None:
            return None
        return {
            "pump_id": pump.id,
            "pump_name": pump.name,
            "flow_ml_per_second": pump.calibration_ml_per_second,
        }
