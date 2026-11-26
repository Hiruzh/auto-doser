"""Share API state and commands across Auto Doser entities."""

import logging
from asyncio import Lock
from collections.abc import Awaitable, Callable
from dataclasses import replace
from datetime import timedelta

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_URL
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import (
    ConfigEntryAuthFailed,
    HomeAssistantError,
    ServiceValidationError,
)
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import ApiError, AuthError, AutoDoserApi, Pump, Snapshot
from .const import MAX_DOSE_ML


class AutoDoserCoordinator(DataUpdateCoordinator[Snapshot]):
    """Keep the Home Assistant representation in sync with the doser."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, api: AutoDoserApi) -> None:
        super().__init__(
            hass,
            logging.getLogger(__name__),
            config_entry=entry,
            name="Auto Doser",
            update_interval=timedelta(seconds=15),
            always_update=False,
        )
        self.api = api
        self.url = entry.data[CONF_URL]
        self.manual_volumes: dict[tuple[int, int], float] = {}
        self._schedule_lock = Lock()

    async def _async_update_data(self) -> Snapshot:
        try:
            snapshot = await self.api.snapshot()
            current = {(pump.id, pump.gpio_pin) for pump in snapshot.pumps.values()}
            for key in self.manual_volumes.keys() - current:
                del self.manual_volumes[key]
            return snapshot
        except AuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except ApiError as err:
            raise UpdateFailed(str(err)) from err

    async def async_command(
        self, command: Callable[[], Awaitable[None]], *, refresh: bool = True
    ) -> None:
        """Run a command once and report an unconfirmed response as an error."""
        try:
            await command()
        except ApiError as err:
            raise HomeAssistantError(str(err)) from err
        if refresh:
            await self.async_request_refresh()

    async def _verify_pump(self, pump_id: int, gpio_pin: int) -> Pump:
        pump = await self.api.pump(pump_id)
        if pump.gpio_pin != gpio_pin:
            raise ServiceValidationError(
                "The pump output changed. Select its current device in Home Assistant."
            )
        return pump

    async def async_dose(self, pump_id: int, gpio_pin: int, volume: float) -> None:
        """Queue a manual dose. Never resend an unconfirmed dose."""
        if not 0 < volume <= MAX_DOSE_ML:
            raise ServiceValidationError(
                f"Enter a dose greater than 0 and at most {MAX_DOSE_ML} ml."
            )

        async def send_dose() -> None:
            pump = await self._verify_pump(pump_id, gpio_pin)
            if not pump.is_active or not pump.calibration_ml_per_second:
                raise ServiceValidationError("The pump must be enabled and calibrated.")
            await self.api.dose(pump_id, volume)

        await self.async_command(send_dose, refresh=False)

    async def async_schedule_command(
        self, pump_id: int, gpio_pin: int, command: Callable[[], Awaitable[None]]
    ) -> None:
        """Serialize schedule edits within Home Assistant and verify the pump output."""

        async def update() -> None:
            await self._verify_pump(pump_id, gpio_pin)
            await command()

        async with self._schedule_lock:
            await self.async_command(update)

    async def async_stop(self) -> None:
        """Update the UI only after the device acknowledges the stop."""
        try:
            await self.api.stop()
        except ApiError as err:
            raise HomeAssistantError(f"Stop not confirmed. {err}") from err
        if self.last_update_success:
            self.async_set_updated_data(replace(self.data, state="EMERGENCY_STOPPED"))
        await self.async_request_refresh()
