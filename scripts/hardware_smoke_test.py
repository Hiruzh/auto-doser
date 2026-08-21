import time

from auto_doser.domain.pump import Pump
from auto_doser.hardware.lgpio_pump import LgpioPumpHardware

pump = Pump(
    id=1,
    name="Test pump",
    gpio_pin=13,
    pwm_duty_cycle=0.5,
    calibration_ml_per_second=1.0,
    is_active=True,
)

hardware = LgpioPumpHardware()

try:
    print("Starting output...")
    hardware.start(pump)

    time.sleep(14.83)

    print("Stopping output...")
    hardware.stop(pump)

finally:
    hardware.close()