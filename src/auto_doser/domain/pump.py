from dataclasses import dataclass


@dataclass(slots=True)
class Pump:
    """Represents a pump in the auto-doser system."""
    
    name: str
    gpio_pin: int  # GPIO pin number for controlling the pump
    pwm_duty_cycle: float  # PWM duty cycle for controlling the pump speed
    calibration_ml_per_second: float | None  # Flow rate in milliliters per second for calibration
    is_active: bool = False
    id: int | None = None

    def __post_init__(self):
        """Post-initialization to validate the pump parameters."""
        if not self.name.strip():
            raise ValueError("Pump name cannot be empty.")
        
        if not (0 <= self.pwm_duty_cycle <= 1.0):
            raise ValueError("PWM duty cycle must be between 0 and 1.0.")
        
        if self.calibration_ml_per_second is not None and self.calibration_ml_per_second <= 0:
            raise ValueError("Calibration flow rate must be a positive value.")