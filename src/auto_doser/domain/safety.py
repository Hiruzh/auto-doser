
from dataclasses import dataclass


@dataclass(frozen=True)
class SafetyLimits:
    max_single_dose_ml: float = 20.0
    max_continuous_runtime_seconds: float = 120.0
    min_calibration_ml_per_second: float = 0.01
    max_calibration_ml_per_second: float = 10.0
    max_daily_volume_ml: float = 100.0