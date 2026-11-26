"""Auto Doser integration for Home Assistant."""

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_PASSWORD, CONF_URL, Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.typing import ConfigType

from .api import AutoDoserApi
from .coordinator import AutoDoserCoordinator
from .services import async_setup_services

type AutoDoserEntry = ConfigEntry[AutoDoserCoordinator]

PLATFORMS = [Platform.BUTTON, Platform.NUMBER, Platform.SENSOR, Platform.SWITCH]


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Register actions even when the device is unavailable."""
    async_setup_services(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: AutoDoserEntry) -> bool:
    """Set up a connected doser."""
    api = AutoDoserApi(
        async_get_clientsession(hass), entry.data[CONF_URL], entry.data[CONF_PASSWORD]
    )
    coordinator = AutoDoserCoordinator(hass, entry, api)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: AutoDoserEntry) -> bool:
    """Unload the platforms for a disconnected doser."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
