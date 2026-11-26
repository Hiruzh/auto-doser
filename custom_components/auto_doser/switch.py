"""Pause and resume automatic dosing for a pump."""

from dataclasses import asdict, replace
from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import AutoDoserEntry
from .api import Pump, Schedule
from .entity import DoserEntity, add_pump_entities


async def async_setup_entry(
    hass: HomeAssistant, entry: AutoDoserEntry, async_add_entities: AddEntitiesCallback
) -> None:
    """Add a schedule switch for each discovered pump."""
    add_pump_entities(entry, async_add_entities, lambda pump: AutomaticDosing(entry, pump))


class AutomaticDosing(DoserEntity, SwitchEntity):
    """Control an existing schedule without changing its dose settings."""

    _attr_icon = "mdi:calendar-clock"

    def __init__(self, entry: AutoDoserEntry, pump: Pump) -> None:
        super().__init__(entry, "automatic_dosing", "Automatic dosing", pump)
        self._pump_id = pump.id
        self._gpio_pin = pump.gpio_pin

    @property
    def is_on(self) -> bool:
        """Return whether the device currently has an active schedule."""
        schedule = self._schedule
        return schedule is not None and schedule.is_active

    @property
    def extra_state_attributes(self) -> dict:
        """Display the stored plan even while automatic dosing is paused."""
        schedule = self._schedule
        return (
            {"schedule_configured": False}
            if schedule is None
            else {"schedule_configured": True, **asdict(schedule)}
        )

    @property
    def _schedule(self) -> Schedule | None:
        return self.coordinator.data.schedules.get(self._pump_id)

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Resume automatic dosing."""
        await self._set_active(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Pause automatic dosing and preserve the plan."""
        await self._set_active(False)

    async def _set_active(self, active: bool) -> None:
        async def update() -> None:
            schedule = await self.coordinator.api.schedule(self._pump_id)
            if schedule is None:
                if active:
                    raise ServiceValidationError("Create a dosing schedule first.")
                return
            if schedule.is_active != active:
                await self.coordinator.api.set_schedule(
                    self._pump_id, replace(schedule, is_active=active)
                )

        await self.coordinator.async_schedule_command(self._pump_id, self._gpio_pin, update)
