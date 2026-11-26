"""Home Assistant actions for manual dosing and writing complete schedules."""

import voluptuous as vol
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant, ServiceCall, callback
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import device_registry as dr

from .api import Schedule
from .const import DOMAIN, MAX_DOSE_ML
from .coordinator import AutoDoserCoordinator

DEVICE_ID = "device_id"
DAILY_VOLUME = "daily_volume_ml"
DOSES_PER_DAY = "doses_per_day"
START_TIME = "start_time"
IS_ACTIVE = "is_active"
VOLUME = "volume_ml"


@callback
def async_setup_services(hass: HomeAssistant) -> None:
    """Register actions that can target exactly one pump."""

    def get_pump(call: ServiceCall) -> tuple[AutoDoserCoordinator, int, int]:
        device = dr.async_get(hass).async_get(call.data[DEVICE_ID])
        if device:
            for namespace, identifier in device.identifiers:
                if namespace != DOMAIN:
                    continue
                entry_id, _, target = identifier.partition(":")
                pump_id, _, gpio_pin = target.partition(":")
                if not (pump_id.isdecimal() and gpio_pin.isdecimal()):
                    continue
                entry = hass.config_entries.async_get_entry(entry_id)
                if entry and entry.domain == DOMAIN and entry.state is ConfigEntryState.LOADED:
                    coordinator = entry.runtime_data
                    pump = coordinator.data.pumps.get(int(pump_id))
                    if pump is not None and pump.gpio_pin == int(gpio_pin):
                        return coordinator, pump.id, pump.gpio_pin
        raise ServiceValidationError("Select an Auto Doser pump from a loaded integration.")

    async def dose(call: ServiceCall) -> None:
        coordinator, pump_id, gpio_pin = get_pump(call)
        await coordinator.async_dose(pump_id, gpio_pin, call.data[VOLUME])

    async def set_schedule(call: ServiceCall) -> None:
        coordinator, pump_id, gpio_pin = get_pump(call)
        schedule = Schedule(
            daily_volume_ml=call.data[DAILY_VOLUME],
            doses_per_day=call.data[DOSES_PER_DAY],
            start_time=call.data[START_TIME].isoformat(),
            is_active=call.data[IS_ACTIVE],
        )
        await coordinator.async_schedule_command(
            pump_id, gpio_pin, lambda: coordinator.api.set_schedule(pump_id, schedule)
        )

    async def remove_schedule(call: ServiceCall) -> None:
        coordinator, pump_id, gpio_pin = get_pump(call)
        await coordinator.async_schedule_command(
            pump_id, gpio_pin, lambda: coordinator.api.remove_schedule(pump_id)
        )

    hass.services.async_register(
        DOMAIN,
        "dose",
        dose,
        schema=vol.Schema(
            {
                vol.Required(DEVICE_ID): cv.string,
                vol.Required(VOLUME): vol.All(
                    vol.Coerce(float), vol.Range(min=0, min_included=False, max=MAX_DOSE_ML)
                ),
            }
        ),
    )
    hass.services.async_register(
        DOMAIN,
        "set_schedule",
        set_schedule,
        schema=vol.Schema(
            {
                vol.Required(DEVICE_ID): cv.string,
                vol.Required(DAILY_VOLUME): vol.All(
                    vol.Coerce(float), vol.Range(min=0, min_included=False, max=100)
                ),
                vol.Required(DOSES_PER_DAY): vol.All(cv.positive_int, vol.Range(min=1)),
                vol.Required(START_TIME): cv.time,
                vol.Required(IS_ACTIVE): cv.boolean,
            }
        ),
    )
    hass.services.async_register(
        DOMAIN,
        "remove_schedule",
        remove_schedule,
        schema=vol.Schema({vol.Required(DEVICE_ID): cv.string}),
    )
