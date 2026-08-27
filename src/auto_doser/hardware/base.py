from typing import Protocol

from auto_doser.domain.pump import Pump


class PumpHardware(Protocol):
    def __init__(self) -> None:
        """Initializes the pump hardware with the given pump configuration."""
        ...

    def _ensure_claimed(self, pump: Pump) -> None:
        """Ensure that the GPIO pin for the pump is claimed for output."""
        ...
    
    def start(self, pump: Pump) -> None:
        """Start the pump by setting the appropriate PWM signal."""
        ...      
    
    def stop(self, pump: Pump) -> None:
        """Stop the pump by setting the PWM signal to zero."""
        ...
    
    def close(self) -> None:
        """Release any claimed GPIO pins and clean up resources."""
        ...

    def all_off(self, pumps: list[Pump]) -> None:
        ...