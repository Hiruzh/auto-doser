from dataclasses import dataclass

from auto_doser.application.safety import SafetyValidator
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
            safety_validator: SafetyValidator,
    ) -> None:
        self._pump_repository = pump_repository
        self._hardware = hardware
        self._sleeper = sleeper
        self._safety_validator = safety_validator

    async def execute(self, request: DoseRequest) -> None:
        pump = self._pump_repository.get_by_id(request.pump_id)

        if not pump.is_active:
            raise ValueError(f"Pump {pump.name} is not active.")
        
        if pump.calibration_ml_per_second is None:
            raise ValueError("Pump must be calibrated to dose")
        
        self._safety_validator.validate_dose(
            request.volume_ml,
            pump.calibration_ml_per_second
        )

        # Calculate the time to run the pump based on the requested amount and calibration flow rate
        runtime = calculate_runtime(
            request.volume_ml, 
            pump.calibration_ml_per_second
        )
        self._hardware.start(pump)

        try:
            # Here you would implement the actual timing logic to run the pump for 'runtime' seconds.
            # This is a placeholder for demonstration purposes.
            await self._sleeper.sleep(runtime)
        finally:
            self._hardware.stop(pump)





def calculate_runtime(volume_ml: float, flow_rate_ml_s: float) -> float:
    return volume_ml / flow_rate_ml_s
