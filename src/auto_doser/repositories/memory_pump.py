from auto_doser.domain.pump import Pump


class MemoryPumpRepository:
    """Interface for pump repository operations."""

    def __init__(self) -> None:
        self.pumps: dict[int, Pump] = {}

    def get_by_id(self, pump_id: int) -> Pump:
        """Retrieve a pump by its ID."""
        try:
            return self.pumps[pump_id]
        except KeyError:
            raise ValueError(f"Pump with ID {pump_id} not found.")

    def save_pump(self, pump: Pump) -> None:
        """Save or update a pump in the repository."""
        self.pumps[pump.id] = pump