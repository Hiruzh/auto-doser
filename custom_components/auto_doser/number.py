"""Editable volume for manual doses on each pump."""

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.const import UnitOfVolume
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import AutoDoserEntry
from .api import Pump
from .const import MAX_DOSE_ML
from .entity import DoserEntity, add_pump_entities


async def async_setup_entry(
    hass: HomeAssistant, entry: AutoDoserEntry, async_add_entities: AddEntitiesCallback
) -> None:
    """Add a volume field for each discovered pump."""
    add_pump_entities(entry, async_add_entities, lambda pump: ManualVolume(entry, pump))


class ManualVolume(DoserEntity, NumberEntity):
    """Hold an explicitly entered volume without starting a pump."""

    _attr_mode = NumberMode.BOX
    _attr_native_min_value = 0.01
    _attr_native_max_value = MAX_DOSE_ML
    _attr_native_step = 0.01
    _attr_native_unit_of_measurement = UnitOfVolume.MILLILITERS

    def __init__(self, entry: AutoDoserEntry, pump: Pump) -> None:
        super().__init__(entry, "manual_volume", "Manual dose volume", pump)
        self._target = (pump.id, pump.gpio_pin)

    @property
    def native_value(self) -> float | None:
        """Return the amount queued by the companion button."""
        return self.coordinator.manual_volumes.get(self._target)

    async def async_set_native_value(self, value: float) -> None:
        """Store the entered amount in Home Assistant."""
        self.coordinator.manual_volumes[self._target] = value
        self.async_write_ha_state()
