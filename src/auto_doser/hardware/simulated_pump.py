import logging

from auto_doser.domain.pump import Pump


logger = logging.getLogger(__name__)


class SimulatedPumpHardware:
    def start(self, pump: Pump) -> None:
        logger.info(
            "SIMULATED start pump %s on GPIO %s",
            pump.id,
            pump.gpio_pin,
        )
    def _ensure_claimed(self, pump: Pump) -> None:
        """Ensure that the GPIO pin for the pump is claimed for output."""
        ...
        
    def stop(self, pump: Pump) -> None:
        logger.info(
            "SIMULATED stop pump %s",
            pump.id,
        )

    def all_off(self, pumps: list[Pump]) -> None:
        logger.info(
            "SIMULATED all pumps off: %s",
            [pump.id for pump in pumps],
        )

    def close(self) -> None:
        logger.info("SIMULATED hardware closed")