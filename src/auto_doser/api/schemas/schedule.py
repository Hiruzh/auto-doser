from datetime import time

from pydantic import BaseModel, Field


class ScheduleUpdate(BaseModel):
    daily_volume_ml: float = Field(gt=0)
    doses_per_day: int = Field(gt=0)
    start_time: time
    is_active: bool


class ScheduleResponse(BaseModel):
    daily_volume_ml: float
    doses_per_day: int
    start_time: time
    is_active: bool