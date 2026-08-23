from pathlib import Path

from auto_doser.domain.pump import Pump
from auto_doser.repositories.pump.sqlite_pump import SQLitePumpRepository


def test_save_and_get_pump(tmp_path: Path) -> None:
    db_path = tmp_path / "test.db"

    repository = SQLitePumpRepository(str(db_path))

    pump = Pump(
        id=None,
        name="Test pump",
        gpio_pin=17,
        pwm_duty_cycle=0.5,
        calibration_ml_per_second=0.3462,
        is_active=True,
    )

    saved_pump = repository.save_pump(pump)

    assert saved_pump.id is not None

    loaded_pump = repository.get_by_id(saved_pump.id)

    assert loaded_pump.id == saved_pump.id
    assert loaded_pump.name == "Test pump"
    assert loaded_pump.gpio_pin == 17
    assert loaded_pump.pwm_duty_cycle == 0.5
    assert loaded_pump.calibration_ml_per_second == 0.3462
    assert loaded_pump.is_active is True


def test_update_pump(tmp_path: Path) -> None:
    db_path = tmp_path / "test.db"
    repository = SQLitePumpRepository(str(db_path))

    pump = Pump(
        id=None,
        name="Test pump",
        gpio_pin=17,
        pwm_duty_cycle=0.5,
        calibration_ml_per_second=None,
        is_active=True,
    )

    saved_pump = repository.save_pump(pump)

    saved_pump.calibration_ml_per_second = 0.3462

    updated_pump = repository.update_pump(saved_pump)

    assert updated_pump.calibration_ml_per_second == 0.3462

    loaded_pump = repository.get_by_id(saved_pump.id)

    assert loaded_pump.calibration_ml_per_second == 0.3462


import pytest

from auto_doser.exceptions import PumpAlreadyExistsError, PumpNotFoundError


def test_get_nonexistent_pump_raises_error(tmp_path: Path) -> None:
    repository = SQLitePumpRepository(str(tmp_path / "test.db"))

    with pytest.raises(PumpNotFoundError):
        repository.get_by_id(999)


def test_update_nonexistent_pump_raises_error(tmp_path: Path) -> None:
    repository = SQLitePumpRepository(str(tmp_path / "test.db"))

    pump = Pump(
        id=999,
        name="Ghost pump",
        gpio_pin=17,
        pwm_duty_cycle=0.5,
        calibration_ml_per_second=None,
        is_active=True,
    )

    with pytest.raises(PumpNotFoundError):
        repository.update_pump(pump)


def test_update_pump_without_id_raises_error(tmp_path: Path) -> None:
    repository = SQLitePumpRepository(str(tmp_path / "test.db"))

    pump = Pump(
        id=None,
        name="Test pump",
        gpio_pin=17,
        pwm_duty_cycle=0.5,
        calibration_ml_per_second=None,
        is_active=True,
    )

    with pytest.raises(ValueError):
        repository.update_pump(pump)


def test_cannot_save_two_pumps_with_same_gpio_pin(tmp_path: Path) -> None:
    repository = SQLitePumpRepository(str(tmp_path / "test.db"))

    first_pump = Pump(
        id=None,
        name="Pump 1",
        gpio_pin=17,
        pwm_duty_cycle=0.5,
        calibration_ml_per_second=None,
        is_active=True,
    )

    second_pump = Pump(
        id=None,
        name="Pump 2",
        gpio_pin=17,
        pwm_duty_cycle=0.5,
        calibration_ml_per_second=None,
        is_active=True,
    )

    repository.save_pump(first_pump)

    with pytest.raises(PumpAlreadyExistsError):
        repository.save_pump(second_pump)


def test_saved_pumps_get_different_ids(tmp_path: Path) -> None:
    repository = SQLitePumpRepository(str(tmp_path / "test.db"))

    first_pump = Pump(
        id=None,
        name="Pump 1",
        gpio_pin=17,
        pwm_duty_cycle=0.5,
        calibration_ml_per_second=None,
        is_active=True,
    )

    second_pump = Pump(
        id=None,
        name="Pump 2",
        gpio_pin=18,
        pwm_duty_cycle=0.5,
        calibration_ml_per_second=None,
        is_active=True,
    )

    saved_first = repository.save_pump(first_pump)
    saved_second = repository.save_pump(second_pump)

    assert saved_first.id is not None
    assert saved_second.id is not None
    assert saved_first.id != saved_second.id


def test_delete_pump(tmp_path: Path) -> None:
    repository = SQLitePumpRepository(str(tmp_path / "test.db"))
    saved_pump = repository.save_pump(
        Pump(
            name="Test pump",
            gpio_pin=17,
            pwm_duty_cycle=0.5,
            calibration_ml_per_second=None,
            is_active=True,
        )
    )

    repository.delete(saved_pump.id)

    with pytest.raises(PumpNotFoundError):
        repository.get_by_id(saved_pump.id)


def test_delete_nonexistent_pump_raises_error(tmp_path: Path) -> None:
    repository = SQLitePumpRepository(str(tmp_path / "test.db"))

    with pytest.raises(PumpNotFoundError):
        repository.delete(999)
