import pytest

from auto_doser.domain.pump import Pump
from auto_doser.exceptions import PumpNotFoundError
from auto_doser.repositories.pump.memory_pump import MemoryPumpRepository


def test_delete_pump() -> None:
    repository = MemoryPumpRepository()
    pump = Pump(
        id=1,
        name="Test pump",
        gpio_pin=17,
        pwm_duty_cycle=0.5,
        calibration_ml_per_second=None,
        is_active=True,
    )
    repository.save_pump(pump)

    repository.delete(pump.id)

    assert repository.get_all() == []


def test_delete_nonexistent_pump_raises_error() -> None:
    repository = MemoryPumpRepository()

    with pytest.raises(PumpNotFoundError):
        repository.delete(999)
