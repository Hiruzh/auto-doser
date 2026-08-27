from auto_doser.domain.pump import Pump
from tests.fakes.fake_pump_hardware import FakePumpHardware


def create_pump(
    pump_id: int,
    gpio_pin: int,
) -> Pump:
    return Pump(
        id=pump_id,
        name=f"Pump {pump_id}",
        gpio_pin=gpio_pin,
        pwm_duty_cycle=0.3,
        calibration_ml_per_second=0.5,
        is_active=True,
    )


def test_all_off_receives_all_configured_pumps() -> None:
    hardware = FakePumpHardware()

    pumps = [
        create_pump(
            pump_id=1,
            gpio_pin=17,
        ),
        create_pump(
            pump_id=2,
            gpio_pin=18,
        ),
    ]

    hardware.all_off(pumps)

    assert hardware.all_off_calls == [
        [1, 2]
    ]


def test_close_marks_hardware_closed() -> None:
    hardware = FakePumpHardware()

    hardware.close()

    assert hardware.closed is True