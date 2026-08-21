
from auto_doser.application.calibration import CalibrationService
from auto_doser.application.dosing import DoseExecutor, DoseRequest
from auto_doser.application.execution_coordinator import ExecutionCoordinator
from auto_doser.application.monotonic_clock import MonotonicClock
from auto_doser.application.sleeper.real_sleeper import RealSleeper
from auto_doser.domain.pump import Pump
from auto_doser.hardware.lgpio_pump import LgpioPumpHardware
from auto_doser.repositories.memory_pump import MemoryPumpRepository

pump = Pump(
    id=1,
    name="Test pump",
    gpio_pin=13,
    pwm_duty_cycle=0.5,
    calibration_ml_per_second=1.0,
    is_active=True,
)

pump_repository = MemoryPumpRepository()
pump_repository.save_pump(pump)

hardware = LgpioPumpHardware()

dosing_executor = DoseExecutor(
    pump_repository=pump_repository,
    hardware=hardware,
    sleeper=RealSleeper(),
)

calibration_service = CalibrationService(
    pump_repository=pump_repository,
    hardware=hardware,
    clock=MonotonicClock(),
)

execution_coordinator = ExecutionCoordinator(
    dosing_executor=dosing_executor,
    calibration_service=calibration_service,
)

#execution_coordinator.run()



    
    
    


