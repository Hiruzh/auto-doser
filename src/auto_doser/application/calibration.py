
from auto_doser.application.clock.monotonic_clock import MonotonicClock as Clock
from auto_doser.application.safety import SafetyValidator
from auto_doser.domain.pump import Pump
from auto_doser.exceptions import PumpStopError
from auto_doser.hardware.base import PumpHardware
from auto_doser.repositories.pump.pump import PumpRepository


class CalibrationService:
    def __init__(self, 
                pump_repository: PumpRepository, 
                hardware: PumpHardware, 
                clock: Clock,
                safety_validator: SafetyValidator,
                ) -> None:
        self._pump_repository = pump_repository
        self._hardware = hardware
        self._clock = clock
        self._pump: Pump | None = None
        self._start_time: float | None = None
        self._elapsed_time: float | None = None
        self._safety_validator = safety_validator


    def start_calibration(self, pump_id: int) -> None:
        
        self._start_time = None
        self._elapsed_time = None
        
        self._pump = self._pump_repository.get_by_id(pump_id)
        
        self._hardware.start(self._pump)

        self._start_time = self._clock.now()

    def abort_calibration(self) -> None:
        if self._pump is None or self._start_time is None:
            raise ValueError("Calibration was not started.")
        
        
        self._hardware.stop(self._pump)
        
        self._pump = None
        self._start_time = None
        self._elapsed_time = None

    def stop_calibration(self) -> None:

        
        if self._pump is None or self._start_time is None:
            raise ValueError("Calibration was not started.")

        try:
            self._hardware.stop(self._pump)

        except Exception as e:
            raise PumpStopError(f"Failed to stop pump {self._pump.id}") from e
        
        self._elapsed_time = self._clock.now() - self._start_time
        if self._elapsed_time <= 0:
            raise ValueError("Elapsed time must be positive.")


    def complete_calibration(self, volume_ml: float) -> None:

        if self._pump is None or self._start_time is None:
            raise ValueError("Calibration was not started.")
        if self._elapsed_time is None:
            raise ValueError("Calibration was not stopped.")
        
        # Calculate the new calibration value based on the measured volume and elapsed time
        calibration_ml_per_second = volume_ml / self._elapsed_time
        self._safety_validator.validate_calibration(calibration_ml_per_second=calibration_ml_per_second)
        self._pump.calibration_ml_per_second = calibration_ml_per_second
        self._pump_repository.update_pump(self._pump)

        # Reset the state after calibration is complete
        self._pump = None
        self._start_time = None
        self._elapsed_time = None

