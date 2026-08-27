from auto_doser.domain.safety import SafetyLimits
from auto_doser.domain.schedule import DoseSchedule
from auto_doser.exceptions import UnsafeCalibrationError, UnsafeDoseError


class SafetyValidator:
    def __init__(self, limits: SafetyLimits) -> None:
            self._limits = limits

    def validate_dose(self, volume_ml: float, calibration_ml_per_second: float,) -> None:

        if volume_ml > self._limits.max_single_dose_ml:
            raise UnsafeDoseError("Dose exceeds maximum single dose.")

        if volume_ml <= 0:
            raise UnsafeDoseError("Dose volume must be greater than zero.")

        self.validate_calibration(calibration_ml_per_second)
            

        runtime_seconds = volume_ml / calibration_ml_per_second
        if runtime_seconds > self._limits.max_continuous_runtime_seconds:
            raise UnsafeDoseError("Dose exceeds maximum runtime.")

    def validate_schedule(self, schedule: DoseSchedule) -> None:
        if schedule.daily_volume_ml > self._limits.max_daily_volume_ml:
            raise UnsafeDoseError(
                "Daily volume exceeds maximum allowed volume."
            )

    def validate_calibration(self, calibration_ml_per_second: float):
        if not(
            self._limits.min_calibration_ml_per_second
            <= calibration_ml_per_second
            <= self._limits.max_calibration_ml_per_second
        ):
            raise UnsafeCalibrationError("Pump calibration is outside allowed limits.")
            

        