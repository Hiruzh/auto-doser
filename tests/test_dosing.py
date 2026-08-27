import pytest

from auto_doser.application.dosing import DoseExecutor, DoseRequest
from auto_doser.application.safety import SafetyValidator
from auto_doser.domain.pump import Pump
from auto_doser.domain.safety import SafetyLimits
from auto_doser.exceptions import UnsafeDoseError
from tests.fakes.fake_pump_hardware import FakePumpHardware
from tests.fakes.fake_pump_repository import FakePumpRepository
from tests.fakes.fake_sleeper import FakeSleeper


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


@pytest.mark.asyncio
async def test_dose_executor_doses_requested_volume() -> None:
    pump = Pump(
        id=1,
        name="Test pump",
        gpio_pin=17,
        pwm_duty_cycle=0.3,
        calibration_ml_per_second=0.5,
        is_active=True,
    )

    repository = FakePumpRepository([pump])
    hardware = FakePumpHardware()
    sleeper = FakeSleeper()

    executor = DoseExecutor(
        pump_repository=repository,
        hardware=hardware,
        sleeper=sleeper,
        safety_validator=create_safety_validator(),
    )

    await executor.execute(
        DoseRequest(
            pump_id=1,
            volume_ml=5.0,
        )
    )

    assert hardware.started_pumps == [1]
    assert sleeper.sleep_calls == [10.0]
    assert hardware.stopped_pumps == [1]


@pytest.mark.asyncio
async def test_pump_is_stopped_if_execution_fails() -> None:
    pump = Pump(
        id=1,
        name="Test pump",
        gpio_pin=17,
        pwm_duty_cycle=0.3,
        calibration_ml_per_second=0.5,
        is_active=True,
    )

    repository = FakePumpRepository([pump])
    hardware = FakePumpHardware()
    sleeper = FakeSleeper(error=RuntimeError("Test failure"))

    executor = DoseExecutor(
        pump_repository=repository,
        hardware=hardware,
        sleeper=sleeper,
        safety_validator=create_safety_validator(),
    )

    with pytest.raises(RuntimeError):
        await executor.execute(
            DoseRequest(
                pump_id=1,
                volume_ml=5.0,
            )
        )

    assert hardware.started_pumps == [1]
    assert hardware.stopped_pumps == [1]


@pytest.mark.asyncio
async def test_unsafe_dose_does_not_start_pump() -> None:
    pump = Pump(
        id=1,
        name="Test pump",
        gpio_pin=17,
        pwm_duty_cycle=0.3,
        calibration_ml_per_second=0.5,
        is_active=True,
    )

    repository = FakePumpRepository([pump])
    hardware = FakePumpHardware()
    sleeper = FakeSleeper()

    executor = DoseExecutor(
        pump_repository=repository,
        hardware=hardware,
        sleeper=sleeper,
        safety_validator=create_safety_validator(),
    )

    with pytest.raises(
        UnsafeDoseError,
        match="maximum single dose",
    ):
        await executor.execute(
            DoseRequest(
                pump_id=1,
                volume_ml=25.0,
            )
        )

    assert hardware.started_pumps == []
    assert hardware.stopped_pumps == []
    assert sleeper.sleep_calls == []