from typing import Protocol

from auto_doser.domain.pump import Pump


class PumpHardware(Protocol):
    def __init__(self, pump: Pump) -> None:
        self.pump = pump

    def start(self) -> None:
        """Starts the pump."""
        ...
    def stop(self) -> None:
        """Stops the pump."""
        ...