"""Manual dose and software stop buttons."""

from homeassistant.components.button import ButtonEntity
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import AutoDoserEntry
from .api import Pump
from .entity import DoserEntity, add_pump_entities


async def async_setup_entry(
    hass: HomeAssistant, entry: AutoDoserEntry, async_add_entities: AddEntitiesCallback
) -> None:
    """Add the doser stop button and a button for each discovered pump."""
    async_add_entities([StopButton(entry)])
    add_pump_entities(entry, async_add_entities, lambda pump: DoseButton(entry, pump))


class StopButton(DoserEntity, ButtonEntity):
    """Request a software stop for the whole doser."""

    _attr_icon = "mdi:stop-circle-outline"

    def __init__(self, entry: AutoDoserEntry) -> None:
        super().__init__(entry, "stop", "Stop all pumps")

    async def async_press(self) -> None:
        """Stop running and queued work."""
        await self.coordinator.async_stop()

    @property
    def available(self) -> bool:
        """Allow a stop attempt even when the last poll failed."""
        return True


class DoseButton(DoserEntity, ButtonEntity):
    """Queue a manual dose using the volume entered on this pump."""

    _attr_icon = "mdi:water-plus-outline"

    def __init__(self, entry: AutoDoserEntry, pump: Pump) -> None:
        super().__init__(entry, "dose", "Queue manual dose", pump)
        self._target = (pump.id, pump.gpio_pin)

    async def async_press(self) -> None:
        """Queue one dose after the user enters an explicit amount."""
        volume = self.coordinator.manual_volumes.get(self._target)
        if volume is None:
            raise ServiceValidationError("Set the manual dose volume first.")
        await self.coordinator.async_dose(*self._target, volume)
