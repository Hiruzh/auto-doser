from auto_doser.application.real_sleeper import RealSleeper

from auto_doser.application.calibration import CalibrationService
from auto_doser.application.dosing import DoseExecutor, DoseRequest
from auto_doser.application.clock.monotonic_clock import MonotonicClock
from auto_doser.domain.pump import Pump
from auto_doser.hardware.lgpio_pump import LgpioPumpHardware
from auto_doser.repositories.memory_pump import MemoryPumpRepository

DOSE_VOLUME_ML = 5.0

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

dosing_executor = DoseExecutor(
    pump_repository=pump_repository,
    hardware=hardware,
    sleeper=RealSleeper(),
)

def calibrate() -> None:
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

try:

    calibrate()
    input(f"Press Enter to START dosing {DOSE_VOLUME_ML} ml...")
    dose_request = DoseRequest(
            pump_id=pump.id,
            volume_ml=DOSE_VOLUME_ML
        )
    dosing_executor.execute(dose_request)

    

finally:
    hardware.close()

