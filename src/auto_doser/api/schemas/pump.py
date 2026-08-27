from pydantic import BaseModel, Field


class PumpCreate(BaseModel):
    name: str
    gpio_pin: int
    pwm_duty_cycle: float = Field(
        ge=0.0,
        le=1.0,
    )
    is_active: bool = True


class PumpUpdate(BaseModel):
    name: str
    gpio_pin: int
    pwm_duty_cycle: float = Field(
        ge=0.0,
        le=1.0,
    )
    is_active: bool


class PumpResponse(BaseModel):
    id: int
    name: str
    gpio_pin: int
    pwm_duty_cycle: float
    calibration_ml_per_second: float | None
    is_active: bool

class ManualDoseRequest(BaseModel):
    volume_ml: float = Field(gt=0)