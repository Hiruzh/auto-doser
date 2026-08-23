from auto_doser.application.calibration import CalibrationService
from auto_doser.application.monotonic_clock import MonotonicClock
from auto_doser.domain.pump import Pump
from auto_doser.hardware.lgpio_pump import LgpioPumpHardware
from auto_doser.repositories.pump.memory_pump import MemoryPumpRepository

pump = Pump(
    id=1,
    name="Test pump",
    gpio_pin=13,
    pwm_duty_cycle=0.5,
    calibration_ml_per_second=None,
    is_active=True,
)

pump_repository = MemoryPumpRepository()
pump_repository.save_pump(pump)

hardware = LgpioPumpHardware()

calibration = CalibrationService(
    pump_repository=pump_repository,
    hardware=hardware,
    clock=MonotonicClock(),
)

try:
    input("Press Enter to START calibration...")
    calibration.start_calibration(pump.id)

    input("Press Enter to STOP calibration...")
    calibration.stop_calibration()

    volume_ml = float(input("Measured volume (ml): "))

    calibration.complete_calibration(volume_ml)

    calibrated_pump = pump_repository.get_by_id(pump.id)

    print(
        f"Calibration complete: "
        f"{calibrated_pump.calibration_ml_per_second:.4f} ml/s"
    )

finally:
    hardware.close()