from dataclasses import dataclass
from datetime import time


@dataclass
class DoseSchedule:
    pump_id: int
    daily_volume_ml: float
    doses_per_day: int
    start_time: time
    is_active: bool = True
    id: int | None = None
    