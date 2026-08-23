from typing import Protocol

from auto_doser.domain.pump import Pump


class PumpRepository(Protocol):
    """Interface for pump repository operations."""

    def get_by_id(self, pump_id: int) -> Pump:
        """Retrieve a pump by its ID."""

        ...

    def save_pump(self, pump: Pump) -> Pump:
        """Save a pump in the repository."""
        ...

    def update_pump(self, pump: Pump) -> Pump:
        """Update a pump in the repository."""
        ...

    def delete(self, pump_id: int) -> None:
        """Delete a pump by its ID."""
        ...

    def get_all(self) -> list[Pump]:
        """Get all pumps."""
        ...
