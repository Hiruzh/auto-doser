from typing import Protocol

from auto_doser.domain.pump import Pump


class PumpRepository(Protocol):
    """Interface for pump repository operations."""
    pumps: dict[int, Pump]

    def get_by_id(self, pump_id: int) -> Pump:
        """Retrieve a pump by its ID."""

        ...

    def save_pump(self, pump: Pump) -> None:
        """Save or update a pump in the repository."""
        ...