import pytest

from auto_doser.application.calibration import CalibrationService
from auto_doser.application.safety import SafetyValidator
from auto_doser.domain.pump import Pump
from auto_doser.domain.safety import SafetyLimits
from auto_doser.exceptions import UnsafeCalibrationError
from tests.fakes.fake_pump_hardware import FakePumpHardware
from tests.fakes.fake_pump_repository import FakePumpRepository


class FakeClock:
    def __init__(self, current_time: float = 0.0) -> None:
        self._current_time = current_time

    def now(self) -> float:
        return self._current_time

    def advance(self, seconds: float) -> None:
        self._current_time += seconds


def create_safety_validator() -> SafetyValidator:
    return SafetyValidator(
        SafetyLimits(
            max_single_dose_ml=20.0,
            max_continuous_runtime_seconds=120.0,
            min_calibration_ml_per_second=0.01,
            max_calibration_ml_per_second=10.0,
            max_daily_volume_ml=100.0,
        )
    )


def create_pump() -> Pump:
    return Pump(
        id=1,
        name="Test pump",
        gpio_pin=17,
        pwm_duty_cycle=0.3,
        calibration_ml_per_second=None,
        is_active=True,
    )


def test_valid_calibration_is_saved() -> None:
    pump = create_pump()
    repository = FakePumpRepository([pump])
    hardware = FakePumpHardware()
    clock = FakeClock()

    service = CalibrationService(
        pump_repository=repository,
        hardware=hardware,
        clock=clock,
        safety_validator=create_safety_validator(),
    )

    service.start_calibration(1)

    clock.advance(10.0)

    service.stop_calibration()
    service.complete_calibration(5.0)

    saved_pump = repository.get_by_id(1)

    assert saved_pump.calibration_ml_per_second == pytest.approx(0.5)
    assert hardware.started_pumps == [1]
    assert hardware.stopped_pumps == [1]


def test_invalid_calibration_is_not_saved() -> None:
    pump = create_pump()
    repository = FakePumpRepository([pump])
    hardware = FakePumpHardware()
    clock = FakeClock()

    service = CalibrationService(
        pump_repository=repository,
        hardware=hardware,
        clock=clock,
        safety_validator=create_safety_validator(),
    )

    service.start_calibration(1)

    clock.advance(1.0)

    service.stop_calibration()

    with pytest.raises(
        UnsafeCalibrationError,
        match="outside allowed limits",
    ):
        service.complete_calibration(20.0)

    saved_pump = repository.get_by_id(1)

    assert saved_pump.calibration_ml_per_second is None
    assert hardware.started_pumps == [1]
    assert hardware.stopped_pumps == [1]