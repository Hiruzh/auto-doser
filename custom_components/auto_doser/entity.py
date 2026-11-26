"""Entity and device registration shared by Auto Doser platforms."""

from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING

from homeassistant.core import callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .api import Pump
from .const import DOMAIN
from .coordinator import AutoDoserCoordinator

if TYPE_CHECKING:
    from . import AutoDoserEntry


class DoserEntity(CoordinatorEntity[AutoDoserCoordinator]):
    """Associate an entity with the doser or one of its pumps."""

    _attr_has_entity_name = True

    def __init__(
        self, entry: AutoDoserEntry, key: str, name: str, pump: Pump | None = None
    ) -> None:
        super().__init__(entry.runtime_data)
        self._pump_identity = (pump.id, pump.gpio_pin) if pump else None
        self._attr_name = name
        identifier = f"{entry.entry_id}:{pump.id}:{pump.gpio_pin}" if pump else entry.entry_id
        self._attr_unique_id = f"{identifier}:{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, identifier)},
            name=f"{entry.title} {pump.name}" if pump else entry.title,
            configuration_url=self.coordinator.url,
            via_device=(DOMAIN, entry.entry_id) if pump else None,
        )

    @property
    def available(self) -> bool:
        """Make removed pumps or unreachable devices unavailable."""
        if not super().available:
            return False
        if self._pump_identity is None:
            return True
        pump_id, gpio_pin = self._pump_identity
        pump = self.coordinator.data.pumps.get(pump_id)
        return pump is not None and pump.gpio_pin == gpio_pin


@callback
def add_pump_entities(
    entry: AutoDoserEntry,
    async_add_entities: AddEntitiesCallback,
    factory: Callable[[Pump], DoserEntity],
) -> None:
    """Discover pumps at setup and when one is added in the doser UI."""
    seen: set[tuple[int, int]] = set()
    coordinator = entry.runtime_data

    @callback
    def discover() -> None:
        current = {(pump.id, pump.gpio_pin): pump for pump in coordinator.data.pumps.values()}
        new_ids = current.keys() - seen
        if new_ids:
            async_add_entities([factory(current[identity]) for identity in sorted(new_ids)])
            seen.update(new_ids)

    discover()
    entry.async_on_unload(coordinator.async_add_listener(discover))
