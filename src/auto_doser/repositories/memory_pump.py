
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

    def save_pump(self, pump: Pump) -> Pump:
        """Save or update a pump in the repository."""
        if pump.id is not None:
            self.pumps[pump.id] = pump
        return pump

    def update_pump(self, pump:Pump) -> Pump:
        """Save or update a pump in the repository."""
        if pump.id is not None:
            self.pumps[pump.id] = pump
        return pump

    def get_all(self) -> list[Pump]:
        return list(self.pumps.values())