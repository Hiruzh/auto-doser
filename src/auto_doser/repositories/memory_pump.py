from auto_doser.domain.pump import Pump


class MemoryPumpRepository:
    """Interface for pump repository operations."""

    def __init__(self) -> None:
        self.pumps: dict[int, Pump] = {}

    def get_by_id(self, pump_id: int) -> Pump:
        """Retrieve a pump by its ID."""

        return self.pumps.get(pump_id)

    def save_pump(self, pump: Pump) -> None:
        """Save or update a pump in the repository."""
        self.pumps[pump.id] = pump