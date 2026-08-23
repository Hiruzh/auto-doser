from dataclasses import dataclass

from auto_doser.application.sleeper.sleeper import Sleeper
from auto_doser.hardware.base import PumpHardware
from auto_doser.repositories.pump.pump import PumpRepository


@dataclass(slots=True, frozen=True)
class DoseRequest:
    pump_id: int
    volume_ml: float  

class DoseExecutor:
    def __init__(
            self,
            pump_repository: PumpRepository,
            hardware: PumpHardware,
            sleeper: Sleeper,
    ) -> None:
        self.pump_repository = pump_repository
        self.hardware = hardware
        self.sleeper = sleeper

    async def execute(self, request: DoseRequest) -> None:
        pump = self.pump_repository.get_by_id(request.pump_id)

        if not pump.is_active:
            raise ValueError(f"Pump {pump.name} is not active.")

        if pump.calibration_ml_per_second <= 0:
            raise ValueError(f"Pump {pump.name} has invalid calibration flow rate.")

        # Calculate the time to run the pump based on the requested amount and calibration flow rate
        runtime = calculate_runtime(request.volume_ml, pump.calibration_ml_per_second)

        self.hardware.start(pump)

        try:
            # Here you would implement the actual timing logic to run the pump for 'runtime' seconds.
            # This is a placeholder for demonstration purposes.
            await self.sleeper.sleep(runtime)
        finally:
            self.hardware.stop(pump)





def calculate_runtime(volume_ml: float, flow_rate_ml_s: float) -> float:
    return volume_ml / flow_rate_ml_s
