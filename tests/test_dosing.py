import pytest

from auto_doser.application.dosing import DoseExecutor, DoseRequest
from auto_doser.domain.pump import Pump
from tests.fakes.fake_pump_hardware import FakePumpHardware
from tests.fakes.fake_pump_repository import FakePumpRepository
from tests.fakes.fake_sleeper import FakeSleeper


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